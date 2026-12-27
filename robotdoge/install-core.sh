#!/bin/sh
# Opt-in installation of the pinned upstream Linux release into a private directory.
set -eu
umask 077
test "$(uname -sm)" = "Linux x86_64" || { echo "Use the matching upstream source build on this platform." >&2; exit 1; }
version=1.14.9
archive=dogecoin-$version-x86_64-linux-gnu.tar.gz
sha=4f227117b411a7c98622c970986e27bcfc3f547a72bef65e7d9e82989175d4f8
base=${XDG_DATA_HOME:-"$HOME/.local/share"}/ssotabots
case "$base" in /*) ;; *) echo "Expected absolute data path" >&2; exit 2;; esac
dir="$base/dogecoin-$version"
test ! -e "$dir" || { echo "Installation directory already exists. Use the installed bin directory." >&2; exit 2; }
mkdir -p "$base"
tmp=$(mktemp -d "$base/.core.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
trap 'exit 130' INT TERM
case "$#" in
  0) curl --fail --show-error --silent --location --proto '=https' --proto-redir '=https' \
       "https://github.com/dogecoin/dogecoin/releases/download/v$version/$archive" -o "$tmp/$archive" ;;
  1) cp -- "$1" "$tmp/$archive" ;;
  *) echo "Usage: sh robotdoge/install-core.sh [signed-release-archive.tar.gz]" >&2; exit 2 ;;
esac
(
  cd "$tmp"
  printf '%s  %s\n' "$sha" "$archive" | sha256sum -c - >&2
  tar -xzf "$archive" "dogecoin-$version/bin/dogecoind" "dogecoin-$version/bin/dogecoin-cli"
  mv -T -n "dogecoin-$version" "$dir"
  test ! -e "dogecoin-$version"
)
printf '%s\n' "$dir/bin"
