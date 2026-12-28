#!/bin/sh
set -eu
cd "$(dirname "$0")"
product="Riff-Deck"
target="${1:-$HOME/.local/opt/byobots/$product-3}"
if [ -e "$target" ]; then echo "Target exists. Run its run.sh or specify a new directory." >&2;exit 1;fi
case "$(uname -s)/$(uname -m)" in Linux/x86_64) ;; *) echo 'This packaged executable requires Linux x86-64. See the CMake guide.';exit 1;;esac
mkdir -p "$target"
for file in bin models product.json assets Console.html scripts run.sh ros.sh Guide.pdf; do
 cp -R "$file" "$target/"
done
chmod +x "$target"/run.sh "$target"/ros.sh "$target"/bin/linux/byobots "$target"/bin/linux/byobots-pgp "$target"/bin/ros/byobots_ros
"$target"/run.sh --self-test
echo "Installed $product in $target"
if [ "${2:-}" != "--no-launch" ];then exec "$target"/run.sh;fi
