#!/bin/sh
set -eu
ulimit -c 0
sdk=/psion/epoc_cpp_sdk
gnu=/psion/gcc-3.0-psion-98r2-9/bin
lib=$sdk/epoc32/release/marm/rel
export PATH="$gnu:$sdk/epoc32/tools:$PATH"
export TMP=.

build()
{
    name=$1
    cycles=$2
    uid=$3
    arm-epoc-pe-g++ -c -O -Wall -nostdinc -I "$sdk/epoc32/include" -I . \
        -march=armv4 -mapcs-32 -mshort-load-bytes -msoft-float -fcheck-new -fvtable-thunks \
        -D__GCC32__ -D__EPOC32__ -D__MARM__ -D__SYMBIAN32__ -D__PSISOFT32__ -D__EXE__ -DNDEBUG \
        -DPSIAUDIO_M1_CYCLES="$cycles" psiaudiom1.cpp -o "$name.o"
    arm-epoc-pe-ld -s -e _E32Startup --base-file "$name.bas" -o "$name.first.pe" \
        "$lib/eexe.o" "$name.o" "$lib/efsrv.lib" "$lib/euser.lib"
    arm-epoc-pe-dlltool --as=arm-epoc-pe-as --output-exp "$name.exp" --base-file "$name.bas" \
        "$lib/eexe.o" "$name.o" "$lib/efsrv.lib" "$lib/euser.lib"
    arm-epoc-pe-ld -s -e _E32Startup -Map "$name.map" -o "$name.pe" "$name.exp" \
        "$lib/eexe.o" "$name.o" "$lib/efsrv.lib" "$lib/euser.lib"
    petran "$name.pe" "$name.exe" -nocall -uid1 0x1000007a -uid2 0 -uid3 "$uid"
    arm-epoc-pe-objdump -p "$name.pe" > "$name-pe.txt"
    arm-epoc-pe-objdump -d "$name.pe" > "$name-arm.txt"
}
build PsiAudioProbe 0 0x0f505303
build PsiAudioOnce 1 0x0f505304
build PsiAudioStress 50 0x0f505305
