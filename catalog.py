"""Build the local catalog. Only publish packages you trust to run."""
from pathlib import Path
import json, hashlib, re, shutil, tarfile, tempfile, os
ROOT=Path(__file__).resolve().parent
LIB=ROOT/'catalog'
PARTS=['Wallpaper','Colors','Icons','Panel','Widgets']
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def atomic(path,data):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,indent=2)+'\n')
    tmp.replace(path)
def listing():
    return json.loads((LIB/'index.json').read_text()) if (LIB/'index.json').exists() else []
def publish(path,preview_path=None):
    path=Path(path).resolve()
    LIB.mkdir(exist_ok=True)
    with tarfile.open(path,'r:gz') as t:
        names={i.name for i in t}
        meta=next((i for i in names if i.count('/')==1 and i.endswith(('/plasmorph.json','/themer.json'))),None)
        sw='Stillwater/org.stillwater.desktop/contents/'
        li='Lunar-Ink/data/plasma/look-and-feel/org.mooncat.lunarink/contents/'
        if meta:
            m=json.load(t.extractfile(meta))
            folder=meta.split('/')[0]
            profile='custom'
            preview=folder+'/preview.png'
        elif sw+'setup/installer.py' in names:
            folder='Stillwater'
            profile='stillwater'
            version=json.load(t.extractfile('Stillwater/org.stillwater.desktop/metadata.json'))['KPlugin']['Version']
            m=dict(id=profile,name=folder,version=version,palette=['#235456','#78aea2','#e2e9cf','#f5be88','#cd765d'],parts=PARTS)
            preview=sw+'previews/preview.png'
        elif li+'defaults' in names:
            folder='Lunar-Ink'
            profile='lunar-ink'
            ver=re.search(r'Personal-([\d.]+)\.tar',path.name)
            m=dict(id=profile,name='Lunar Ink',version=ver[1] if ver else '1.0.1',palette=['#202032','#555073','#9d88cf','#d8c5ff','#efacc7'],parts=PARTS)
            preview=li+'previews/fullscreenpreview.jpg'
        else:raise ValueError('Choose a Personal archive or a Plasmorph bundle with plasmorph.json.')
        if not re.fullmatch('[a-z0-9][a-z0-9-]{0,60}',m['id']) or not re.fullmatch(r'[\w.-]+',folder) or folder in ('.','..'):raise ValueError('Invalid theme ID or folder')
        if not all(isinstance(m[k],str) and 0<len(m[k])<60 for k in ['name','version']):raise ValueError('Invalid name or version')
        if not isinstance(m['parts'],list) or not set(m['parts'])<=set(PARTS):raise ValueError('Invalid parts')
        if len(m['palette'])!=5 or not all(re.fullmatch('#[a-fA-F0-9]{6}',c) for c in m['palette']):raise ValueError('Provide five hex colors')
        if folder+'/install.sh' not in names:raise ValueError('Missing install.sh')
        pic=t.getmember(preview)
        if not pic.isfile() or pic.size>16000000:raise ValueError('Invalid preview')
        data=t.extractfile(pic).read()
    ext=Path(preview).suffix
    if preview_path:
        data=Path(preview_path).read_bytes()
        ext='.png'
    import gi
    gi.require_version('GdkPixbuf','2.0')
    from gi.repository import GdkPixbuf
    loader=GdkPixbuf.PixbufLoader.new_with_type('png' if ext=='.png' else 'jpeg')
    loader.set_size(100,60)
    loader.write(data)
    loader.close()
    if not loader.get_pixbuf():raise ValueError('Unreadable theme preview')
    sha=digest(path)
    stem=m['id']+'-'+sha[:12]
    entry={k:m[k] for k in ['id','name','version','palette','parts']}
    entry.update(folder=folder,profile=profile,sha256=sha,file=stem+'.tar.gz',image=stem+ext,size=path.stat().st_size)
    dest=LIB/entry['file']
    if dest!=path:
        with tempfile.NamedTemporaryFile(dir=LIB,delete=False) as f:
            with path.open('rb') as source:shutil.copyfileobj(source,f)
        os.chmod(f.name,0o644)
        os.replace(f.name,dest)
    (LIB/entry['image']).write_bytes(data)
    items=[i for i in listing() if i['id']!=entry['id']]
    atomic(LIB/'index.json',items+[entry])
    return entry
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('package',type=Path)
    parser.add_argument('--preview',type=Path,help='Override the preview with a desktop PNG')
    args=parser.parse_args()
    print('Published',publish(args.package,args.preview)['name'])
