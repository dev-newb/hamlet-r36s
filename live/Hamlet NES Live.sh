#!/bin/bash
# Keep this port and its bookmarks separate from RetroArch and the cached player.
set -eu
cd "$(dirname "$0")/hamlet-live"
export SDL_AUDIODRIVER=alsa
export SDL_ASSERT=always_ignore
exec /usr/bin/python3 -B -u -X faulthandler player.py "$@" >/tmp/hamlet-live.log 2>&1
