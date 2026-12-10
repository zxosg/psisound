#!/bin/sh
# Read-only Synology SDK probe. Supply a provisioned key and pre-trusted host.
set -eu

if [ "$#" -ne 3 ]; then
    echo "Usage: $0 user@host port identity_file" >&2
    exit 2
fi
endpoint=$1
port=$2
identity=$3
case "$endpoint" in
    -*|''|*[!A-Za-z0-9._@-]*) echo "Invalid SSH endpoint" >&2; exit 2 ;;
esac
case "$port" in
    ''|*[!0-9]*) echo "Invalid SSH port" >&2; exit 2 ;;
esac
if [ ! -r "$identity" ]; then
    echo "SDK SSH identity is unavailable: $identity" >&2
    exit 2
fi

ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=yes \
    -o IdentitiesOnly=yes -i "$identity" -p "$port" "$endpoint" 'sh -se' <<'REMOTE'
sdk=/psion/epoc_cpp_sdk
tools=/psion/gcc-3.0-psion-98r2-9/bin
test -d "$sdk/epoc32/include"
test -d "$sdk/epoc32/release/marm/rel"
for name in g++ ld dlltool as objdump; do
    test -x "$tools/arm-epoc-pe-$name"
done
test -r "$sdk/epoc32/tools/petran.exe" || command -v petran
"$tools/arm-epoc-pe-g++" --version
wine --version
REMOTE
