#!/bin/bash
# Standalone ArkOS theatre. SDL uses the same output as the rest of ArkOS.
set -eu
cd "$(dirname "$0")/hamlet-nes"
export SDL_AUDIODRIVER=alsa
export SDL_ASSERT=always_ignore
export PYTHONDONTWRITEBYTECODE=1
exec /usr/bin/python3 -B -u -X faulthandler player.py "$@" >/tmp/hamlet-nes.log 2>&1
