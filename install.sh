#!/bin/bash
# Run on ArkOS after prepare.py. All paths are local on the handheld.
set -euo pipefail
cd "$(dirname "$0")"
dest="${1:-/roms/ports}"
port="$dest/hamlet-nes"
mkdir -p "$port"
# A fresh install supplies the theatre in stage/. An upgrade reuses it.
for file in stage.bin play.opus index.json; do
  if [[ ! -e "$port/$file" ]]; then
    test -s "stage/$file"
    cp "stage/$file" "$port/$file.new"
    mv "$port/$file.new" "$port/$file"
  fi
done
for name in boot.json boot.rgb boot.pcm player.py; do
  test -s "$name"
  cp "$name" "$port/$name.new"
  cmp "$name" "$port/$name.new"
done
(cd "$port" && python3 - <<'PYTHON'
# Attenuate residual DC at the splice using a 10 ms fade on the silent title.
from pathlib import Path
import array
p=Path('boot.pcm.new')
with p.open('r+b') as f:
    f.seek(-480*4,2)
    a=array.array('h',f.read())
    print('Last 10 ms peak',max(map(abs,a)))
    for i,s in enumerate(a):
        a[i]=int(s*(479-i//2)/479)
    f.seek(-480*4,2)
    f.write(a.tobytes())
PYTHON
)
if [[ -e "$port/player.py" && ! -e "$port/player-v1.py" ]]; then
  cp "$port/player.py" "$port/player-v1.py"
fi
for name in README.txt SHA256SUMS; do
  if [[ -e "$port/$name" && ! -e "$port/$name.v1" ]]; then
    cp "$port/$name" "$port/$name.v1"
  fi
done
for name in boot.pcm boot.rgb boot.json player.py; do
  mv "$port/$name.new" "$port/$name"
done
cp README.txt "$port/README.txt"
for name in Do-the-Mario-LICENSE.txt RatNES-LICENSE.txt; do
  if [[ -e "$name" ]]; then cp "$name" "$port/$name"; fi
done
if [[ ! -e "$dest/Hamlet NES.sh" ]]; then
  cp "Hamlet NES.sh" "$dest/Hamlet NES.sh"
  chmod +x "$dest/Hamlet NES.sh"
fi
cd "$port"
sha256sum stage.bin index.json play.opus boot.pcm boot.rgb boot.json player.py README.txt > SHA256SUMS.new
mv SHA256SUMS.new SHA256SUMS
sha256sum -c SHA256SUMS
