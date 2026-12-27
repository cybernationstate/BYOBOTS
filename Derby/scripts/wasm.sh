#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
zig cc -target wasm32-freestanding -x c++ -std=c++20 -fno-exceptions -fno-rtti -Oz -g0 -nostdlib -Wl,--strip-all -Wl,--no-entry -Wl,--export=reset -Wl,--export=arm -Wl,--export=input -Wl,--export=beat -Wl,--export=step -Wl,--export=value -o web/core.wasm src/browser.cpp
