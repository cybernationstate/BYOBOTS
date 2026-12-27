#!/bin/sh
# One isolated wallet per physical installation. Run from any directory.
set -eu
umask 077
project=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
product=${1:-}
case "$product" in
  Pip) rpc=23551 ;;
  Kabosu-P1G) rpc=23552 ;;
  Riff-Deck) rpc=23553 ;;
  *) echo "Usage: robotdoge/run.sh Pip|Kabosu-P1G|Riff-Deck [host options]" >&2; exit 2 ;;
esac
shift
instance=${RD_INSTANCE:-one}
case "$instance" in ''|.|..|*[!A-Za-z0-9_-]*) echo "Use a short installation label" >&2;exit 2;; esac
state=${XDG_DATA_HOME:-"$HOME/.local/share"}/ssotabots/"$product"-"$instance"
case "$state" in /*) ;; *) echo "Expected absolute data path" >&2;exit 2;; esac
for opt in "$@"; do
  case "$opt" in --wallet-dir|--profile|--root|--mcp|--core-port) echo "Reserved option $opt" >&2;exit 2;;esac
done
build="$project/build/robotdoge-$product"
ros=${SOTA_ROS2:-OFF}
case "$ros" in ON|OFF) ;; *) echo "Set SOTA_ROS2 to ON or OFF" >&2;exit 2;;esac
cmake -S "$project/$product" -B "$build" -DSOTA_ROBOTDOGE=ON -DSOTA_TLS=ON -DSOTA_ROS2="$ros" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build" --parallel "${BUILD_JOBS:-2}"
mkdir -p "$state"
case "$(realpath "$state")/" in "$project"/*) echo "Use a private data path outside the checkout" >&2;exit 2;; esac
test "$(stat -c %a "$state")" = 700 || { echo "Use a private mode 0700 state directory" >&2;exit 2; }
printf 'Read the owner code locally from %s/owner.code after startup. Keep it private.\n' "$state"
cd "$project/$product"
set -- --wallet-dir "$state" "$@"
if [ -n "${DOGECOIN_BIN:-}" ]; then
  rpc=${RD_CORE_PORT:-$rpc}
  case "$rpc" in ''|*[!0-9]*) exit 2;;esac
  case "$DOGECOIN_BIN" in /*) ;; *) echo "DOGECOIN_BIN must be an absolute directory" >&2; exit 2;; esac
  mkdir -p "$state/core"
  "$DOGECOIN_BIN/dogecoind" -server=1 -regtest -datadir="$state/core" -listen=0 -connect=0 -dnsseed=0 -discover=0 -rpcbind=127.0.0.1 -rpcport="$rpc" -printtoconsole=0 &
  daemon=$!
  cleanup(){
    if [ -n "${host:-}" ];then kill "$host" 2>/dev/null || true;fi
    kill "$daemon" 2>/dev/null || true
    wait "$daemon" 2>/dev/null || true
  }
  trap cleanup EXIT
  trap 'exit 130' INT TERM
  tries=0
  until "$DOGECOIN_BIN/dogecoin-cli" -regtest -datadir="$state/core" -rpcport="$rpc" getblockcount >/dev/null 2>&1; do
    tries=$((tries+1))
    if [ "$tries" -gt 30 ] || ! kill -0 "$daemon" 2>/dev/null;then echo "Core regtest unavailable" >&2; exit 1;fi
    sleep 1
  done
  kill -0 "$daemon"
  set -- --core-port "$rpc" "$@"
fi
if [ "$ros" = ON ]; then
  set -- "$build/sota_ros" --console "$@"
else
  set -- "$build/sota" --root "$PWD" "$@"
fi
if [ -n "${daemon:-}" ]; then
  "$@" &
  host=$!
  wait "$host"
  host=''
else
  exec "$@"
fi
