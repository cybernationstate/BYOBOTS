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
data=${XDG_DATA_HOME:-"$HOME/.local/share"}
case "$data" in /*) ;; *) echo "Expected absolute data path" >&2;exit 2;; esac
# Recognize existing wallets in place. Never copy a private key or guess
# between two identities, including pre-R4 names on either side of the rename.
set_state() {
  candidate=$1
  if [ -e "$candidate" ] || [ -L "$candidate" ]; then
    if [ -n "$state" ]; then
      echo "Two state directories exist. Stop both hosts and select the intended state offline." >&2
      exit 2
    fi
    state=$candidate
  fi
}
state=
for root in "$data/byobots/botchain" "$data/ssotabots/botchain"; do
  set_state "$root/$product-$instance"
  case "$product" in
    Derby) set_state "$root/Pip-$instance" ;;
    FoxyBot) set_state "$root/Kabosu-P1G-$instance" ;;
  esac
done
state=${state:-"$data/byobots/botchain/$product-$instance"}
for opt in "$@"; do
  case "$opt" in --wallet-dir|--profile|--root|--mcp) echo "Reserved option $opt" >&2;exit 2;;esac
done
build="$project/build/botchain-$product"
ros=${BYOBOTS_ROS2:-${SOTA_ROS2:-OFF}}
case "$ros" in ON|OFF) ;; *) echo "Set BYOBOTS_ROS2 to ON or OFF" >&2;exit 2;;esac
cmake -S "$project/$product" -B "$build" -DBYOBOTS_BOTCHAIN=ON -DBYOBOTS_TLS=ON -DBYOBOTS_ROS2="$ros" -DCMAKE_BUILD_TYPE=Release
cmake --build "$build" --parallel "${BUILD_JOBS:-2}"
mkdir -p "$state"
case "$(realpath "$state")/" in "$project"/*) echo "Use a private data path outside the checkout" >&2;exit 2;; esac
test "$(stat -c %a "$state")" = 700 || { echo "Use a private mode 0700 state directory" >&2;exit 2; }
printf 'Read the owner code locally from %s/owner.code after startup. Keep it private.\n' "$state"
cd "$project/$product"
set -- --wallet-dir "$state" "$@"
if [ "$ros" = ON ];then
  exec "$build/byobots_ros" --console "$@"
fi
exec "$build/byobots" --root "$PWD" "$@"
