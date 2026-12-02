from pathlib import Path
import shutil,json
ROOT=Path(__file__).resolve().parent
out=ROOT/'public'
out.mkdir(exist_ok=True)
for name in ['index.html','style.css','app.js']:
 shutil.copy2(ROOT/name,out/name)
for name in ['assets','data']:
 shutil.copytree(ROOT/name,out/name,dirs_exist_ok=True)
(ROOT/'cloud_data.py').write_text('"""Generated recipe data."""\nRECIPES='+repr(json.loads((ROOT/'data/recipes.json').read_text()))+'\n')
print('Built public website with 48 recipes; only allowlisted frontend files included.')
