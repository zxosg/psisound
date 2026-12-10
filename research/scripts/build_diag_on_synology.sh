#!/bin/sh
# Build on the SDK host and fetch the local research artifacts.
set -eu

if [ "$#" -ne 5 ]; then
    echo "Usage: $0 epocsdk@host port (--key FILE | --agent SOCKET) NEW_OUTPUT_DIR" >&2
    exit 2
fi
endpoint=$1
port=$2
auth=$3
credential=$4
out=$5
case "$endpoint" in
    epocsdk@?*) ;;
    *) echo "Use the Synology SDK build account." >&2; exit 2 ;;
esac
case "$endpoint" in
    *[!A-Za-z0-9._@-]*) echo "Invalid SSH endpoint." >&2; exit 2 ;;
esac
case "$port" in
    ''|*[!0-9]*) echo "Invalid SSH port." >&2; exit 2 ;;
esac
case "$auth" in
    --key)
        if [ ! -r "$credential" ]; then
            echo "SDK SSH identity is unavailable: $credential" >&2
            exit 2
        fi
        set -- -o IdentitiesOnly=yes -i "$credential"
        ;;
    --agent)
        if [ ! -S "$credential" ]; then
            echo "SDK SSH agent is unavailable: $credential" >&2
            exit 2
        fi
        set -- -o "IdentityAgent=$credential"
        ;;
    *) echo "Select --key or --agent." >&2; exit 2 ;;
esac

research=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
mkdir -- "$out"
COPYFILE_DISABLE=1 tar --format ustar -cf "$scratch/upload.tar" -C "$research" \
    diagnostic/psiaudiodiag.cpp diagnostic/psiaudiodiagclient.cpp \
    diagnostic/psiaudiodiag.def diagnostic/ekern-netbook.def diagnostic/build-sdk.sh \
    diagnostic/normalize_implib.py diagnostic/armv4_probe.cpp \
    abi/diag_contract.h abi/netbook_r5_kernel_candidate.h

if ! ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=yes \
        "$@" -p "$port" "$endpoint" '
    set -eu
    project=/workspace/cppapps/PsiSound
    mkdir -p "$project"
    dir=$(mktemp -d "$project/m0-diag.XXXXXXXX")
    trap '\''rm -rf -- "$dir"'\'' EXIT
    cd "$dir"
    tar -xf -
    cp abi/*.h diagnostic/
    cd diagnostic
    sh -x build-sdk.sh >&2
    tar -cf - PsiAudioDiag.ldd PsiAudioDiagClient.exe sdk-version.txt \
        diag.map client.map diag-pe.txt client-pe.txt diag-arm.txt client-arm.txt ekern-implib-members.txt armv4-probe.txt
' < "$scratch/upload.tar" > "$scratch/received.tar" 2> "$out/build.log"; then
    cat "$out/build.log" >&2
    exit 1
fi

tar -xf "$scratch/received.tar" -C "$out" \
    PsiAudioDiag.ldd PsiAudioDiagClient.exe sdk-version.txt \
    diag.map client.map diag-pe.txt client-pe.txt diag-arm.txt client-arm.txt ekern-implib-members.txt armv4-probe.txt
python3 -B "$research/scripts/check_diag_e32.py" --check-build "$out" > "$out/e32-audit.json"
