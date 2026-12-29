"""Local installer backend for trusted KDE Plasma 6 bundles."""
from catalog import LIB, digest
from pathlib import Path
import platform, sys, os, shutil, subprocess, tarfile, tempfile, datetime, json, time, fcntl
HOME=Path.home()
DATA=Path(os.environ.get('XDG_DATA_HOME') or HOME/'.local/share')
CFG=Path(os.environ.get('XDG_CONFIG_HOME') or HOME/'.config')
STATE=Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')/'plasmorph'
def run(*args,cwd=None,stdin='',timeout=240):
    r=subprocess.run(args,cwd=cwd,text=True,input=stdin,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=timeout)
    if r.returncode:raise RuntimeError(r.stdout[-1400:] or str(args[0])+' failed')
    return r.stdout
def shell(js):
    return run('qdbus6','org.kde.plasmashell','/PlasmaShell','org.kde.PlasmaShell.evaluateScript',js)
def unpack(archive,folder):
    with tarfile.open(archive,'r:gz') as t:t.extractall(folder,filter='data')
def copy(src,dest):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if src.is_dir():shutil.copytree(src,dest,symlinks=True)
    else:shutil.copy2(src,dest)
def deploy(src,rel,backup):
    dest=DATA/rel
    if dest.is_symlink():raise RuntimeError('Refusing to replace a linked folder: '+str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        new=Path(tmp)/'new'
        copy(src,new)
        if dest.exists():
            copy(dest,backup/'data'/rel)
            dest.rename(Path(tmp)/'old')
        try:new.rename(dest)
        except Exception:
            if (Path(tmp)/'old').exists():(Path(tmp)/'old').rename(dest)
            raise
    with (backup/'installed.txt').open('a') as f:print(rel,file=f)
def scripts(src,sw):
    raw=next((src/'layouts').glob('*.js')).read_text()
    if sw:
        pre,mid=raw.split('api.loadSerializedLayout(')
        placement,repair=mid.split('var desktop=',1)[1].split('// STILLWATER PANEL REPAIR')
        panel=pre+'api.loadSerializedLayout({serializationFormatVersion:"1",desktops:[],panels:[panel]});'
        desk=pre.split('var pins=')[0]+'var desktop='+placement
    else:
        pre,mid=raw.split('plasma.loadSerializedLayout(layout);')
        placement,tail=mid.split('panels().forEach(function(panel)')
        panel=pre+'layout.desktops=[]; plasma.loadSerializedLayout(layout);'
        repair=pre+'panels().forEach(function(panel)'+tail
        desk=pre+placement
    return panel,repair,desk
def layout(src,sw,parts):
    panel,repair,desk=scripts(src,sw)
    if 'Panel' in parts:
        # Keep old panels until the replacements exist.
        out=shell('var previous=panels();\n'+panel+'''
var fresh=panels().filter(function(p){return !previous.some(function(x){return x.id===p.id;});});
if(fresh.length===EXPECTED && fresh.every(function(p){return p.widgets().length>0;})){
 previous.forEach(function(p){p.remove();}); print("panel-ready");
}else{fresh.forEach(function(p){p.remove();});}
'''.replace('EXPECTED','1' if sw else '2'))
        if 'panel-ready' not in out:raise RuntimeError('Panel creation failed. '+out)
        for _ in range(15):
            time.sleep(.4)
            if 'Stillwater panel ready' in shell(repair) or not sw:break
        else:raise RuntimeError('Panel installed but tray initialization timed out.')
    if 'Widgets' in parts:
        out=shell('''var target=desktopsForActivity(currentActivity())[0];
var previous=target.widgets();
'''+desk+'''
if(target.widgets().length>=previous.length+EXPECTED){
 previous.forEach(function(w){w.remove();});print("widgets-ready");
}else{print("Could not place all widgets");}
'''.replace('EXPECTED','5' if sw else '3'))
        if 'widgets-ready' not in out:raise RuntimeError(out or 'Could not place widgets')
def select(root,sw,parts,b,progress):
    src=root/('org.stillwater.desktop/contents' if sw else 'data/plasma/look-and-feel/org.mooncat.lunarink/contents')
    data=root/'data'
    theme='Stillwater' if sw else 'LunarInk'
    if set(parts)&{'Panel','Widgets'}:scripts(src,sw)
    if 'Icons' in parts:
        progress('Installing icons…')
        icon='Stillwater-Circle' if sw else 'Papirus-Dark'
        change=shutil.which('plasma-changeicons') or next(Path('/usr/lib').glob('**/libexec/plasma-changeicons'),None)
        if not change:raise RuntimeError('Plasma icon switcher unavailable')
        stage=root/'icon-stage'
        stage.mkdir()
        if sw:unpack(src/'icons.tar.gz',stage)
        elif not all((DATA/'icons'/n/'index.theme').is_file() for n in ('Papirus','Papirus-Dark')):
            progress('Extracting Papirus icons…')
            run('tar','--no-same-owner','-xzf',root/'extras/papirus.tar.gz','-C',stage)
        else:(stage/'icons').mkdir()
        icons=stage if sw else stage/'icons'
        for path in icons.iterdir():
            if not sw and (DATA/'icons'/path.name).exists():continue
            deploy(path,Path('icons')/path.name,b)
        run(change,icon)
    if 'Colors' in parts:
        progress('Applying colors…')
        rel=Path('color-schemes')/(theme+'.colors')
        deploy(src/'colors' if sw else data/rel,rel,b)
        run('plasma-apply-colorscheme',theme)
    if 'Wallpaper' in parts:
        progress('Setting wallpaper…')
        rel=Path('wallpapers')/theme/'contents/images'/('3840x2160.png' if sw else '3840x2160.jpg')
        deploy(src/'wallpaper.png' if sw else data/rel,rel,b)
        run('plasma-apply-wallpaperimage',DATA/rel)
    if set(parts)&{'Panel','Widgets'}:
        progress('Installing Plasma components…')
        widgets=src/'widgets' if sw else data/'plasma/plasmoids'
        desktop={'focus','tasks','calendar','monitor','weather','lunardate','duskweather','duskmeters'}
        for p in widgets.iterdir():
            part='Widgets' if p.name.split('.')[-1] in desktop else 'Panel'
            if part in parts:
                rel=Path('plasma/plasmoids')/p.name
                if p.name.startswith('luisbocanegra') and (DATA/rel).exists():continue
                deploy(p,rel,b)
        if not sw and 'Panel' in parts:
            tr=data/'org.mooncat.lunarink/translate'
            if platform.machine()=='x86_64' and sys.version_info[:2]==(3,13) and platform.freedesktop_os_release().get('ID')=='debian' and platform.freedesktop_os_release().get('VERSION_ID')=='13':
                unpack(root/'extras/ocr-debian13-amd64.tar.gz',tr)
            else:
                card=tr/'card.py'
                card.write_text(card.read_text().replace("str(base/'usr/bin/tesseract')","'tesseract'").replace("'--tessdata-dir',str(base/'usr/share/tesseract-ocr/5/tessdata'),",""))
            for rel in ['icons/lunarink-grid.svg','org.mooncat.lunarink']:deploy(data/rel,rel,b)
            for p in (data/'applications').glob('*.desktop'):
                p.write_text(p.read_text().replace('@DATA@',str(DATA)))
                deploy(p,Path('applications')/p.name,b)
            if shutil.which('kbuildsycoca6'):run('kbuildsycoca6')
        layout(src,sw,parts)
def install(entry,parts,progress):
    if os.getuid()==0:raise RuntimeError('Run Plasmorph without sudo.')
    if parts is not None and (not parts or not set(parts)<=set(entry['parts'])):raise ValueError('Choose at least one available part.')
    STATE.mkdir(parents=True,exist_ok=True,mode=0o700)
    with (STATE/'lock').open('w') as lock,tempfile.TemporaryDirectory() as tmp:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        progress('Checking package…')
        archive=LIB/entry['file']
        if digest(archive)!=entry['sha256']:raise ValueError('Package changed. Import it again.')
        if ' 6.' not in run('plasmashell','--version') or 'ready' not in shell('print("ready")'):
            raise RuntimeError('Open Plasmorph in a running Plasma 6 desktop.')
        progress('Unpacking '+entry['name']+'…')
        unpack(archive,tmp)
        root=Path(tmp)/entry['folder']
        b=STATE/(datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+entry['id'])
        b.mkdir(mode=0o700)
        for name in 'kdeglobals kdedefaults plasmarc plasmashellrc plasma-org.kde.plasma.desktop-appletsrc kwinrc kcminputrc ksplashrc kglobalshortcutsrc kscreenlockerrc konsolerc'.split():
            if (CFG/name).exists():copy(CFG/name,b/'config'/name)
        progress('Applying '+entry['name']+'…')
        try:
            if entry['profile']=='custom':
                log=run('bash','install.sh',*(['layout'] if parts is None else ['parts',*[p.lower() for p in parts]]),cwd=root)
            elif parts is None:
                sw=entry['profile']=='stillwater'
                log=run('bash','install.sh','layout',*(['--yes'] if sw else []),cwd=root,stdin='' if sw else 'LAYOUT\n',timeout=600)
            else:
                select(root,entry['profile']=='stillwater',parts,b,progress)
                log='Applied '+', '.join(parts)
        except Exception as exc:
            (b/'error.txt').write_text(str(exc))
            raise RuntimeError(str(exc)+'\n\nSettings backup: '+str(b)) from exc
        (b/'result.txt').write_text(log)
        return b
