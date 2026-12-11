#!/usr/bin/env bash
# Build the isolated strict and verified-450 profiles against the pinned native objects.
set -eu
if [[ $# != 2 ]]; then
    echo "Usage: $0 PINNED_UPSTREAM_CHECKOUT OUTPUT_HARNESS" >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd)
upstream=$(cd -- "$1" && pwd)
out=$2
test "$(git -C "$upstream" rev-parse HEAD)" = 774e230e8f9e9c4cf188b164910f6bb8d54609c6
git -C "$upstream" diff --quiet HEAD
test -f "$upstream/harness/obj/arm710.o"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir "$work/core" "$work/harness"
cp "$upstream/core/sa1100.cpp" "$work/core/"
cp "$upstream/harness/run.cpp" "$work/harness/"
patch -s -d "$work" -p1 < "$here/strict-rom.patch"
patch -s -d "$work" -p1 < "$here/rom-observer.patch"
objs=()
for obj in "$upstream"/harness/obj/*.o; do
    if [[ ${obj##*/} != sa1100.o ]]; then objs+=("$obj"); fi
done
flags=(-O3 -flto -std=c++17 -DPSION_PROFILE_CYCLES -Wno-deprecated-declarations -Wno-multichar)
clang++ "${flags[@]}" -I "$upstream/core" -c "$work/core/sa1100.cpp" -o "$work/sa1100.o"
clang++ "${flags[@]}" -I "$upstream/harness" "$work/harness/run.cpp" "${objs[@]}" "$work/sa1100.o" -o "$out"
