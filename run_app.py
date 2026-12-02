"""Start the free local model service and the kitchen app together."""
from pathlib import Path
import json,os,shutil,subprocess,sys,threading,time,signal
from urllib.request import urlopen,Request
import server
ROOT=Path(__file__).resolve().parent
LOCAL_HOST='http://127.0.0.1:11434'
def runtime_environment():
    env=os.environ.copy();env.update(OLLAMA_HOST='127.0.0.1:11434',OLLAMA_MODELS=str(ROOT/'.runtime/models'),OLLAMA_NO_CLOUD='1',OLLAMA_CONTEXT_LENGTH='8192',OLLAMA_NUM_PARALLEL='1');return env
def available():
    try:
        with urlopen(LOCAL_HOST+'/api/version',timeout=1) as r:return bool(json.load(r).get('version'))
    except (OSError,ValueError,TypeError):return False
def start_local():
    if available():return None
    local=ROOT/'.runtime/ollama/ollama';binary=str(local) if local.is_file() else shutil.which('ollama')
    if not binary:return None
    logs=ROOT/'.runtime';logs.mkdir(exist_ok=True)
    with (logs/'ollama.log').open('ab') as log:process=subprocess.Popen([binary,'serve'],env=runtime_environment(),stdout=log,stderr=log)
    for _ in range(75):
        if available():return process
        if process.poll() is not None:break
        time.sleep(.2)
    process.terminate();raise RuntimeError('The local AI service could not start. See .runtime/ollama.log.')
def warm_up():
    try:
        payload=json.dumps({'model':os.getenv('OLLAMA_MODEL','qwen2.5:7b'),'messages':[],'stream':False,'keep_alive':'10m'}).encode()
        with urlopen(Request(LOCAL_HOST+'/api/chat',data=payload,headers={'Content-Type':'application/json'}),timeout=120) as r:r.read()
    except (OSError,ValueError):pass
if __name__=='__main__':
    def interrupted(signum,frame):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupted)
    if hasattr(signal,'SIGHUP'):signal.signal(signal.SIGHUP,interrupted)
    owned=None
    try:
        if server.provider_config()=='ollama':
            owned=start_local()
            if not available():print('Free local model runtime is not installed. Run SETUP_LOCAL_AI.command for setup.',flush=True)
            elif server.local_model_ready():threading.Thread(target=warm_up,daemon=True).start()
            else:print('The local model is not downloaded yet. Run SETUP_LOCAL_AI.command.',flush=True)
        sys.exit(server.main())
    finally:
        if owned and owned.poll() is None:
            owned.terminate()
            try:owned.wait(timeout=10)
            except subprocess.TimeoutExpired:owned.kill()
