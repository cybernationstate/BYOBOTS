#!/bin/sh
# One isolated wallet per physical installation. Run from any directory.
set -eu
umask 077
project=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
product=${1:-}
case "$product" in
  Derby|FoxyBot|Riff-Deck) ;;
  *) echo "Usage: botchain/run.sh Derby|FoxyBot|Riff-Deck [host options]" >&2; exit 2 ;;
esac
shift
instance=${BC_INSTANCE:-one}
case "$instance" in ''|.|..|*[!A-Za-z0-9_-]*) echo "Use a short installation label" >&2;exit 2;; esac
state=${XDG_DATA_HOME:-"$HOME/.local/share"}/ssotabots/botchain/"$product"-"$instance"
case "$state" in /*) ;; *) echo "Expected absolute data path" >&2;exit 2;; esac
# A name change must never silently generate a second identity.
case "$product" in
  Derby) old=Pip ;;
  FoxyBot) old=Kabosu-P1G ;;
  *) old= ;;
esac
if [ -n "$old" ]; then
  prior="$(dirname "$state")/$old-$instance"
  if [ -e "$prior" ]; then
    if [ -e "$state" ]; then
      echo "Two state directories exist. Stop both hosts and select the intended state offline." >&2
      exit 2
    fi
    state="$prior"
  fi
fi
for opt in "$@"; do
  case "$opt" in --wallet-dir|--profile|--root|--mcp) echo "Reserved option $opt" >&2;exit 2;;esac
done
build="$project/build/botchain-$product"
ros=${SOTA_ROS2:-OFF}
case "$ros" in ON|OFF) ;; *) echo "Set SOTA_ROS2 to ON or OFF" >&2;exit 2;;esac
cmake -S "$project/$product" -B "$build" -DSOTA_BOTCHAIN=ON -DSOTA_TLS=ON -DSOTA_ROS2="$ros" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build" --parallel "${BUILD_JOBS:-2}"
mkdir -p "$state"
case "$(realpath "$state")/" in "$project"/*) echo "Use a private data path outside the checkout" >&2;exit 2;; esac
test "$(stat -c %a "$state")" = 700 || { echo "Use a private mode 0700 state directory" >&2;exit 2; }
printf 'Read the owner code locally from %s/owner.code after startup. Keep it private.\n' "$state"
cd "$project/$product"
set -- --wallet-dir "$state" "$@"
if [ "$ros" = ON ];then
  exec "$build/sota_ros" --console "$@"
fi
exec "$build/sota" --root "$PWD" "$@"
