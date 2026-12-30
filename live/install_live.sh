#!/bin/bash
# From the private package on ArkOS, publish a new independent port.
set -euo pipefail
cd "$(dirname "$0")"
dest="${1:-/roms/ports}"
port="$dest/hamlet-live"
launcher="$dest/Hamlet NES Live.sh"
if [[ -e "$port" || -e "$launcher" ]]; then
    echo "There is already a live installation. Leaving it unchanged." >&2
    exit 1
fi
sha256sum -c SHA256SUMS
python3 -B - <<'PY'
from pathlib import Path
from transport import cartridge
cartridge(Path.cwd())
PY
stage=$(mktemp -d "$dest/.hamlet-live.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
for f in hamlet.so cartridge.path live.json inputs.bin states.bin palette.bin \
         emulator.py transport.py check_live.py player.py opening.py README.txt \
         FCEUmm-LICENSE.txt Do-the-Mario-LICENSE.txt RatNES-LICENSE.txt NOTICE.md \
         SHA256SUMS launcher; do
    cp "$f" "$stage/"
done
(cd "$stage" && sha256sum -c SHA256SUMS)
chmod +x "$stage/launcher"
mv "$stage" "$port"
trap - EXIT
cp "$port/launcher" "$launcher.new"
chmod +x "$launcher.new"
mv "$launcher.new" "$launcher"
sync
echo "Installed $launcher"
