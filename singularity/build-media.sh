#!/bin/sh
set -eu
cd "$(dirname "$0")"
temp=$(mktemp)
trap 'rm -f "$temp"' EXIT
if [ -n "${ZIG:-}" ]; then
 set -- "$ZIG" cc -target wasm32-freestanding -x c++
else
 set -- "${CXX:-clang++}" --target=wasm32
fi
"$@" -std=c++20 -Oz -fno-exceptions -fno-rtti -nostdlib -Wl,--no-entry -Wl,--strip-all \
 -Wl,--export=pack -Wl,--export=unpack -Wl,--export=rgba_ptr -Wl,--export=index_ptr \
 -Wl,--export=audio_ptr -Wl,--export=leader -Wl,--export=scan -o "$temp" src/media.cpp
base64 < "$temp" | tr -d '\n' > web/media.b64
printf '\n' >> web/media.b64
