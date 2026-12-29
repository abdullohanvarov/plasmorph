#!/bin/bash
# Creates dist/Plasmorph-<version>-linux.tar.gz with the app and its catalog.
set -eu
cd "$(dirname "$(realpath "$0")")"
version=${1:-0.1.0}
mkdir -p dist
VERSION=$version /usr/bin/python3 -B - <<'PY'
from catalog import LIB,digest,listing
import os,tarfile
with tarfile.open(f"dist/Plasmorph-{os.environ['VERSION']}-linux.tar.gz",'w:gz',compresslevel=1) as t:
    files='app.py catalog.py engine.py style.css install.sh run.sh plasmorph.svg README.md LICENSE catalog/index.json'.split()
    for e in listing():
        if digest(LIB/e['file'])!=e['sha256']:raise ValueError(e['name']+' checksum mismatch')
        files.extend('catalog/'+e[k] for k in ('file','image'))
    for f in files:t.add(f,arcname='Plasmorph/'+f,filter=lambda i:(setattr(i,'uname',''),setattr(i,'gname',''),setattr(i,'uid',0),setattr(i,'gid',0),i)[-1])
PY
(cd dist && sha256sum Plasmorph-*.tar.gz > SHA256SUMS)
