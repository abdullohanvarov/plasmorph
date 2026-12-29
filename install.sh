#!/bin/bash
set -eu
cd "$(dirname "$(realpath "$0")")"
app="$PWD"
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps"
cat > "$apps/io.github.abdullohanvarov.Plasmorph.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Plasmorph
Comment=Browse and mix KDE Plasma themes
Exec="$app/run.sh"
Icon=$app/plasmorph.svg
Terminal=false
Categories=Settings;DesktopSettings;
Keywords=Theme;Wallpaper;Icons;Plasma;
StartupNotify=true
EOF
if command -v kbuildsycoca6 >/dev/null; then kbuildsycoca6 --noincremental >/dev/null 2>&1; fi
echo "Registered Plasmorph from $app"
