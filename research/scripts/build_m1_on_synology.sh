#!/bin/sh
# Build the user-mode M1 runner. No connection to a Psion is used.
set -eu
if [ "$#" -ne 4 ]; then
    echo "Usage: $0 epocsdk@host port identity_file NEW_OUTPUT_DIR" >&2
    exit 2
fi
endpoint=$1
port=$2
key=$3
out=$4
case "$endpoint" in epocsdk@?*) ;; *) exit 2 ;; esac
case "$endpoint" in *[!A-Za-z0-9._@-]*) exit 2 ;; esac
case "$port" in ''|*[!0-9]*) exit 2 ;; esac
test -r "$key"
research=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir -- "$out"
COPYFILE_DISABLE=1 tar --format ustar -cf "$scratch/upload.tar" -C "$research" \
    m1/build-m1-sdk.sh m1/psiaudiom1.cpp m1/sha256.h m1/rom_profiles.h abi/diag_contract.h
if ! ssh -o BatchMode=yes -o IdentitiesOnly=yes -o ConnectTimeout=5 \
    -o StrictHostKeyChecking=yes -i "$key" -p "$port" "$endpoint" '
        set -eu
        dir=$(mktemp -d /workspace/cppapps/PsiSound/m1-build.XXXXXXXX)
        trap '\''rm -rf -- "$dir"'\'' EXIT
        cd "$dir"
        tar -xf -
        cp abi/diag_contract.h m1/
        cd m1
        sh -x build-m1-sdk.sh >&2
        tar -cf - PsiAudio*.exe PsiAudio*.map PsiAudio*-pe.txt PsiAudio*-arm.txt
    ' < "$scratch/upload.tar" > "$scratch/received.tar" 2> "$out/build.log"; then
    cat "$out/build.log" >&2
    exit 1
fi
tar -xf "$scratch/received.tar" -C "$out"
python3 -B "$research/scripts/check_diag_e32.py" --inspect "$out"/PsiAudio*.exe > "$out/e32-audit.json"
