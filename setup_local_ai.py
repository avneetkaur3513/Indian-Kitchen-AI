"""Download official Ollama + free Qwen2.5 locally. No payment or cloud account."""
from pathlib import Path
import hashlib,json,os,platform,subprocess,sys,tarfile,time
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parent
VERSION='v0.40.19'
URL=f'https://github.com/ollama/ollama/releases/download/{VERSION}/ollama-darwin.tgz'

def install_runtime():
    binary=ROOT/'.runtime/ollama/ollama'
    if binary.is_file():return
    if sys.platform!='darwin':raise RuntimeError('For this packaged Mac setup, macOS is required. Install Ollama from ollama.com for another OS.')
    directory=binary.parent;directory.mkdir(parents=True,exist_ok=True);archive=ROOT/'.runtime/ollama-darwin.tgz';last=0;total=0
    print('Downloading the official local AI runtime (~190 MB).',flush=True)
    with urlopen(URL,timeout=60) as response,archive.open('wb') as out:
        while True:
            chunk=response.read(1024*1024)
            if not chunk:break
            out.write(chunk);total+=len(chunk)
            if total-last>32*1024*1024:print(round(total/1024/1024),'MB downloaded',flush=True);last=total
    with tarfile.open(archive) as source:
        base=directory.resolve()
        for member in source.getmembers():
            target=(base/member.name).resolve()
            if not target.is_relative_to(base):raise ValueError('Unsafe runtime archive entry')
            if member.issym() and not (target.parent/member.linkname).resolve().is_relative_to(base):raise ValueError('Unsafe runtime archive symlink')
        source.extractall(base)
    (ROOT/'.runtime/install.json').write_text(json.dumps({'version':VERSION,'source':URL,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}))
    archive.unlink()

def select_free_provider():
    path=ROOT/'.env';lines=path.read_text().splitlines() if path.exists() else []
    lines=[line for line in lines if line.partition('=')[0] not in ('AI_PROVIDER','OLLAMA_MODEL','OLLAMA_URL')]
    lines+=['AI_PROVIDER=ollama','OLLAMA_MODEL=qwen2.5:7b','OLLAMA_URL=http://127.0.0.1:11434']
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w') as f:f.write('\n'.join(lines)+'\n')
    os.chmod(path,0o600)

def main():
    print('Indian Kitchen free local AI setup. No API billing; model download is about4.7 GB.',flush=True)
    install_runtime();select_free_provider()
    # Import after selecting the local-only provider.
    import run_app
    owned=run_app.start_local()
    try:
        payload=json.dumps({'model':'qwen2.5:7b','stream':True}).encode();last={}
        with urlopen(Request('http://127.0.0.1:11434/api/pull',data=payload,headers={'Content-Type':'application/json'}),timeout=300) as response:
            for line in response:
                item=json.loads(line)
                if item.get('error'):raise RuntimeError(item['error'])
                if item.get('total'):
                    bucket=int(10*item.get('completed',0)/item['total']);digest=item.get('digest','')
                    if last.get(digest)!=bucket:last[digest]=bucket;print(item.get('status','Downloading'),str(bucket*10)+'%',flush=True)
                elif last.get('status')!=item.get('status'):last['status']=item.get('status');print(item.get('status'),flush=True)
        print('Local model ready. Start the website with START_MAC.command.',flush=True)
    finally:
        if owned and owned.poll() is None:owned.terminate();owned.wait(timeout=15)
if __name__=='__main__':
    try:main()
    except Exception as e:print('Setup could not finish:',str(e),file=sys.stderr);sys.exit(1)
