#!/bin/sh
# Use the pinned upstream recipe through the native CLI link step.
set -eu
if [ "$#" -ne 1 ]; then
    echo "Usage: $0 PSION_EMULATORS_CHECKOUT" >&2
    exit 2
fi
root=$(CDPATH= cd -- "$1" && pwd)
revision=774e230e8f9e9c4cf188b164910f6bb8d54609c6
test "$(git -C "$root" rev-parse HEAD)" = "$revision"
git -C "$root" diff --quiet HEAD
recipe="$root/harness/build.sh"
temporary=$(mktemp "$root/harness/.wp5-build.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT
# The upstream script delegates native-only tools after this marker.
awk '/^echo "=== Linking audio-harness ==="$/ { found=1; exit }
     { print }
     END { if (!found) exit 1 }' "$recipe" > "$temporary"
CXX=${CXX:-clang++} CC=${CC:-clang} bash "$temporary"
test -x "$root/harness/run"
