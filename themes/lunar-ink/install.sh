#!/bin/bash
# bash install.sh layout                  whole desktop
# bash install.sh parts wallpaper panel   only these parts
set -eu
cd "$(dirname "$(realpath "$0")")"
exec /usr/bin/python3 -B install.py "$@"
