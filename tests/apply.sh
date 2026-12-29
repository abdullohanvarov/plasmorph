#!/bin/bash
# Applies the bundled theme in parts, then in full. Only runs inside tests/session.sh.
set -eu
test -f "$HOME/kwin.log" && test -f "$HOME/shell.log" && test "$WAYLAND_DISPLAY" = sw-test || { echo "Run: bash tests/session.sh apply.sh" >&2; exit 1; }
cd ..
/usr/bin/python3 -B - <<'PY'
from catalog import listing
from engine import *
theme={e['id']:e for e in listing()}['stillwater']
say=lambda s:print(s,flush=True)
def types(what):
    return shell('for(var p of '+what+'())for(var w of p.widgets())print(w.type+" ")')
before=types('panels')
install(theme,['Widgets'],say)
assert types('panels')==before,'Widgets must leave panels alone'
desk=types('desktops')
assert 'org.stillwater.focus' in desk
install(theme,['Panel','Colors','Icons','Wallpaper'],say)
assert 'org.stillwater.launcher' in types('panels') and types('desktops')==desk
assert any(STATE.glob('*-stillwater/config/*')),'No settings backup'
say('PARTS PASSED')
install(theme,None,say)
assert 'org.stillwater.launcher' in types('panels') and 'org.stillwater.focus' in types('desktops')
say('FULL PASSED')
PY
