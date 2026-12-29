#!/bin/sh
cd "$(dirname "$(realpath "$0")")" || exit 1
exec /usr/bin/python3 -B app.py "$@"
