#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
vendor="${1:?path to do-the-mario-ace/vendor}"
export RUSTC_BOOTSTRAP=ppu,nes
mkdir -p build
rustc="$(rustup which rustc)"
target=aarch64-unknown-linux-gnu
compile() {
  "$rustc" --edition=2021 --target="$target" -Copt-level=3 -Ctarget-cpu=cortex-a35 -Ccodegen-units=1 -Cpanic=abort -Crelocation-model=pic -L build -Awarnings "$@"
}
for lib in cpu apu cart ppu nes; do
  args=(-Cembed-bitcode=yes)
  case "$lib" in
    ppu) args=(--extern cart=build/libcart.rlib);;
    nes) for dep in cart cpu ppu apu; do args+=(--extern "$dep=build/lib$dep.rlib"); done;;
  esac
  compile --crate-type=rlib --crate-name "$lib" "$vendor/$lib/lib.rs" "${args[@]}" -o "build/lib$lib.rlib"
done
cp "$vendor/wav.rs" build/wav.rs
compile --crate-type=staticlib --extern cart=build/libcart.rlib --extern nes=build/libnes.rlib -Clto=fat native/replay.rs -o build/libopening.a
