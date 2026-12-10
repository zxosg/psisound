#!/bin/sh
# Run in a private, disposable build directory on the Synology SDK host.
set -eu
ulimit -c 0

sdk=/psion/epoc_cpp_sdk
tools=/psion/gcc-3.0-psion-98r2-9/bin
lib=$sdk/epoc32/release/marm/rel
include=$sdk/epoc32/include
export PATH="$tools:$sdk/epoc32/tools:$PATH"
export TMP=. WINEDEBUG=-all

if command -v petran >/dev/null 2>&1; then
    convert() { petran "$@"; }
else
    convert() { wine "$sdk/epoc32/tools/petran.exe" "$@"; }
fi

arm-epoc-pe-g++ --version > sdk-version.txt
arm-epoc-pe-ld --version >> sdk-version.txt
arm-epoc-pe-dlltool --version >> sdk-version.txt
wine --version >> sdk-version.txt

compile()
{
    arm-epoc-pe-g++ -c -O -Wall -nostdinc -I "$include" -I . \
        -march=armv4 -mapcs-32 -mshort-load-bytes -msoft-float \
        -fcheck-new -fvtable-thunks -D__GCC32__ -D__EPOC32__ -D__MARM__ \
        -D__SYMBIAN32__ -D__PSISOFT32__ -DNDEBUG "$@"
}

arm-epoc-pe-dlltool --as=arm-epoc-pe-as --def ekern-netbook.def \
    --dllname 'EKern[100000B7].exe' --output-lib raw-ekern.lib
python3 normalize_implib.py raw-ekern.lib psi-netbook-ekern.lib
arm-epoc-pe-ar t psi-netbook-ekern.lib > ekern-implib-members.txt

compile -D__DLL__ psiaudiodiag.cpp -o diag.o
compile -D__EXE__ psiaudiodiagclient.cpp -o client.o
compile armv4_probe.cpp -o armv4_probe.o
arm-epoc-pe-objdump -d armv4_probe.o > armv4-probe.txt

link_driver()
{
    arm-epoc-pe-ld -s -e _E32Dll --dll "$@" "$lib/edll.o" \
        diag.o psi-netbook-ekern.lib "$lib/euser.lib"
}

link_driver --base-file diag.bas -o diag.first.pe
arm-epoc-pe-dlltool --as=arm-epoc-pe-as --def psiaudiodiag.def \
    --dllname 'PsiAudioDiag[0F505301].ldd' --output-exp diag.exp \
    --base-file diag.bas "$lib/edll.o" diag.o psi-netbook-ekern.lib "$lib/euser.lib"
link_driver -Map diag.map -o diag.pe diag.exp

link_client()
{
    arm-epoc-pe-ld -s -e _E32Startup "$@" "$lib/eexe.o" client.o "$lib/euser.lib"
}

link_client --base-file client.bas -o client.first.pe
arm-epoc-pe-dlltool --as=arm-epoc-pe-as --output-exp client.exp \
    --base-file client.bas "$lib/eexe.o" client.o "$lib/euser.lib"
link_client -Map client.map -o client.pe client.exp

arm-epoc-pe-objdump -p diag.pe > diag-pe.txt
arm-epoc-pe-objdump -p client.pe > client-pe.txt
arm-epoc-pe-objdump -d diag.pe > diag-arm.txt
arm-epoc-pe-objdump -d client.pe > client-arm.txt

convert diag.pe PsiAudioDiag.ldd -nocall \
    -uid1 0x10000079 -uid2 0x100000ae -uid3 0x0f505301
convert client.pe PsiAudioDiagClient.exe -nocall \
    -uid1 0x1000007a -uid2 0 -uid3 0x0f505302
