#!/bin/bash
# Builds the Lunar Ink package from a checkout of github.com/abdullohanvarov/Lunar-Ink and adds it to the catalog.
# bash themes/lunar-ink/pack.sh /path/to/Lunar-Ink
set -eu
source=$(realpath "$1")/org.abdullohanvarov.lunarink
here=$(dirname "$(realpath "$0")")
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir "$work/Lunar-Ink"
cp -r "$source" "$work/Lunar-Ink/"
cp "$source/contents/previews/preview.png" "$work/Lunar-Ink/preview.png"
cp "$source/contents/LICENSE" "$here"/{plasmorph.json,install.sh,install.py} "$work/Lunar-Ink/"
tar -C "$work" --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner -czf "$work/lunar-ink.tar.gz" Lunar-Ink
cd "$here/../.." && /usr/bin/python3 -B catalog.py "$work/lunar-ink.tar.gz"
