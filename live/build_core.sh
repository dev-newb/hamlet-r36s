#!/bin/bash
# Build the same FCEUmm revision natively on macOS and for 64-bit ArkOS.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out="${1:-$here/../build/live}"
mkdir -p "$out"
cd "$out"
pin=dac51b8e48afffb0532190972b94e4a5aea7d6f1
if [[ ! -d fceumm ]]; then
    git clone https://github.com/libretro/libretro-fceumm.git fceumm
    git -C fceumm checkout --detach "$pin"
fi
test "$(git -C fceumm rev-parse HEAD)" = "$pin"
git -C fceumm diff --quiet "$pin" -- src Makefile.common Makefile.libretro
mkdir -p arm port
# Cross builds need separate objects. Keep the original checkout unmodified.
git -C fceumm archive "$pin" | tar -xf - -C arm
flags=(-O3 -fPIC -D__LIBRETRO__ -DFRONTEND_SUPPORTS_RGB565 -Ifceumm/src -Ifceumm/src/drivers/libretro/libretro-common/include)
opts=(-j6 -f Makefile.libretro HAVE_NTSC=0 HAVE_HDPACK=0 WANT_32BPP=0)
make -C fceumm "${opts[@]}" platform=osx CC=clang
clang "${flags[@]}" -dynamiclib "$here/adapter.c" fceumm/fceumm_libretro.dylib -o host.dylib
cc=("${ZIG:-zig}" cc -target aarch64-linux-gnu.2.28 -mcpu=cortex_a35)
"${cc[@]}" "${flags[@]}" -c "$here/adapter.c" -o adapter.o
make -C arm "${opts[@]}" platform=unix CC="${cc[*]}" GIT_VERSION='" dac51b8"' \
    TARGET=../port/hamlet.so RETROARCH_OBJECTS=../adapter.o \
    SHARED="-shared -s -Wl,--version-script=$here/exports.map -Wl,-z,defs"
cp fceumm/Copying port/FCEUmm-LICENSE.txt
