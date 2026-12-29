"""Applies Lunar Ink to the running Plasma 6 session, whole or in parts."""
from pathlib import Path
import datetime, os, shutil, subprocess, sys

ID = 'org.abdullohanvarov.lunarink'
HOME = Path.home()
DATA = Path(os.environ.get('XDG_DATA_HOME') or HOME/'.local/share')
STATE = Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')/'plasmorph'
TARGET = DATA/'plasma/look-and-feel'/ID
ROOT = TARGET/'contents'
ALL = ['wallpaper', 'colors', 'icons', 'panel', 'widgets']


def run(*args):
    r = subprocess.run([str(a) for a in args], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    if r.returncode:
        raise SystemExit(f'{args[0]} failed: {r.stdout[-800:]}')
    return r.stdout


def shell(js):
    return run('qdbus6', 'org.kde.plasmashell', '/PlasmaShell', 'org.kde.PlasmaShell.evaluateScript', js)


def install_files():
    if TARGET.is_symlink():
        raise SystemExit(f'Refusing to replace a linked folder: {TARGET}')
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    fresh = TARGET.with_name(f'.{ID}.new')
    shutil.rmtree(fresh, ignore_errors=True)
    shutil.copytree(Path(__file__).resolve().parent/ID, fresh)
    if TARGET.exists():
        STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
        shutil.move(TARGET, STATE/f'{datetime.datetime.now():%Y%m%d-%H%M%S-%f}-lunar-ink-previous')
    fresh.rename(TARGET)
    run('/usr/bin/python3', ROOT/'register-artwork.py')


def scripts():
    """Split the theme's own layout script so panels and widgets can be applied separately."""
    text = (ROOT/'layouts/org.kde.plasma.desktop-layout.js').read_text()
    setup, rest = text.split('plasma.loadSerializedLayout(layout);')
    place, finish = rest.split('panels().forEach(function(panel)')
    return setup, place, 'panels().forEach(function(panel)' + finish


def panel():
    setup, _, finish = scripts()
    # Old panels stay until both new ones exist.
    out = shell('var previous=panels();\n' + setup + '''
layout.desktops=[]; plasma.loadSerializedLayout(layout);
var fresh=panels().filter(function(p){return !previous.some(function(x){return x.id===p.id;});});
if(fresh.length===2 && fresh.every(function(p){return p.widgets().length>0;})){
  previous.forEach(function(p){p.remove();}); print("panel-ready");
}else{fresh.forEach(function(p){p.remove();});}''')
    if 'panel-ready' not in out:
        raise SystemExit('Could not create the panels. ' + out)
    shell(setup + finish)


def widgets():
    setup, place, _ = scripts()
    out = shell('var target=desktopsForActivity(currentActivity())[0]; var previous=target.widgets();\n' + setup + place + '''
if(target.widgets().length>=previous.length+3){previous.forEach(function(w){w.remove();}); print("widgets-ready");}''')
    if 'widgets-ready' not in out:
        raise SystemExit('Could not place the widgets. ' + out)


def icons():
    tool = shutil.which('plasma-changeicons') or next(Path('/usr/lib').glob('**/libexec/plasma-changeicons'), None)
    if not tool:
        raise SystemExit('Plasma icon switcher not found')
    run(tool, 'LunarInk-Dark')


steps = {
    'wallpaper': lambda: run('plasma-apply-wallpaperimage', ROOT/'dusk.png'),
    'colors': lambda: run('plasma-apply-colorscheme', 'LunarInk'),
    'icons': icons, 'panel': panel, 'widgets': widgets,
}
mode, chosen = (sys.argv[1] if len(sys.argv) > 1 else ''), sys.argv[2:]
if mode == 'layout':
    chosen = ALL
elif mode != 'parts' or not chosen or not set(chosen) <= set(ALL):
    raise SystemExit('Usage: install.sh layout | install.sh parts ' + ' '.join(ALL))
if os.getuid() == 0:
    raise SystemExit('Run this without sudo.')
install_files()
for name in ALL:
    if name in chosen:
        steps[name]()
        print('Applied', name, flush=True)
