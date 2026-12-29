#!/bin/bash
# Applies one bundled theme in parts, then in full. Only runs inside tests/session.sh.
# THEME=lunar-ink bash tests/session.sh apply.sh
set -eu
test -f "$HOME/kwin.log" && test -f "$HOME/shell.log" && test "$WAYLAND_DISPLAY" = sw-test || { echo "Run: bash tests/session.sh apply.sh" >&2; exit 1; }
cd ..
/usr/bin/python3 -B - <<'PY'
import os
from catalog import listing
from engine import *
name=os.environ.get('THEME','stillwater')
theme={e['id']:e for e in listing()}[name]
panel,desk={'stillwater':('org.stillwater.launcher','org.stillwater.focus'),'lunar-ink':('org.abdullohanvarov.dusknotes','org.abdullohanvarov.lunardate')}[name]
say=lambda s:print(s,flush=True)
def types(what):
    return shell('for(var p of '+what+'())for(var w of p.widgets())print(w.type+" ")')
before=types('panels')
install(theme,['Widgets'],say)
assert types('panels')==before,'Widgets must leave panels alone'
placed=types('desktops')
assert desk in placed,placed
install(theme,['Panel','Colors','Icons','Wallpaper'],say)
assert panel in types('panels') and types('desktops')==placed
assert any(STATE.glob('*-'+name+'/config/*')),'No settings backup'
say(name+' PARTS PASSED')
install(theme,None,say)
assert panel in types('panels') and desk in types('desktops')
say(name+' FULL PASSED')
time.sleep(4)
try:run('spectacle','-b','-n','-f','-o',HOME/'shot.png',timeout=8)
except Exception as exc:say(exc)
PY
