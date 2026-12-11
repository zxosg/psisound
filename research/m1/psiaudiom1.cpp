#include <e32std.h>
#include <e32hal.h>
#include <f32file.h>
#include "diag_contract.h"
#include "sha256.h"

_LIT(KKernel, "Z:\\System\\Libs\\EKern.exe");
_LIT(KEUser, "Z:\\System\\Libs\\EUser.dll");
_LIT(KLddPath, "C:\\PsiAudioM1\\PsiAudioDiag.ldd");
_LIT(KProbeLog, "C:\\PsiAudioM1\\fingerprint.log");
_LIT(KOnceLog, "C:\\PsiAudioM1\\once.log");
_LIT(KStressLog, "C:\\PsiAudioM1\\stress.log");
_LIT(KNetbook, "netBook");
const TInt KMaximumFileBytes = 1024*1024;

struct TRomProfile
    {
    TInt iBuild;
    TInt iKernelBytes;
    const char* iKernelHash;
    TInt iUserBytes;
    const char* iUserHash;
    };

#include "rom_profiles.h"

class Trace
    {
public:
    explicit Trace(RFile& aFile) : iFile(aFile), iError(KErrNone) {}
    void Line(const TDesC8& aLine)
        {
        if (iError == KErrNone)
            {
            iError = iFile.Write(aLine);
            if (iError == KErrNone)
                iError = iFile.Write(_L8("\r\n"));
            if (iError == KErrNone)
                iError = iFile.Flush();
            }
        }
    void Value(const TDesC8& aLabel, TInt aResult)
        {
        TBuf8<120> line;
        line.Format(_L8("%S=%d"), &aLabel, aResult);
        Line(line);
        }
    TInt Error() const { return iError; }

private:
    RFile& iFile;
    TInt iError;
    };

static TInt HashFile(RFs& aFs, const TDesC& aName, TInt& aSize, TDes8& aHex)
    {
    aSize = -1;
    aHex.Zero();
    RFile file;
    TInt error = file.Open(aFs, aName, EFileRead | EFileShareReadersOnly);
    if (error != KErrNone)
        return error;
    error = file.Size(aSize);
    if (error == KErrNone && (aSize <= 0 || aSize > KMaximumFileBytes))
        error = KErrNotSupported;
    Sha256 sha;
    TBuf8<1024> chunk;
    TInt remaining = aSize;
    while (error == KErrNone && remaining > 0)
        {
        TInt count = Min(remaining, chunk.MaxLength());
        error = file.Read(chunk, count);
        if (error != KErrNone)
            break;
        if (chunk.Length() != count)
            {
            error = KErrCorrupt;
            break;
            }
        sha.Update(chunk.Ptr(), count);
        remaining -= count;
        }
    file.Close();
    if (error == KErrNone)
        {
        TUint8 hex[64];
        sha.Hex(hex);
        aHex.Copy(hex, sizeof(hex));
        }
    return error;
    }

static TInt Fingerprint(RFs& aFs, Trace& aTrace, TInt& aMatchedBuild)
    {
    TMachineInfoV1Buf info;
    TInt halError = UserHal::MachineInfo(info);
    aTrace.Value(_L8("machine_info"), halError);
    TInt build = -1;
    TBool netbook = EFalse;
    if (halError == KErrNone)
        {
        const TMachineInfoV1& machine = info();
        build = machine.iRomVersion.iBuild;
        TBuf8<120> line;
        TBuf8<KMaxInfoName> name;
        name.Copy(machine.iMachineName);
        line.Format(_L8("machine_name=%S"), &name);
        aTrace.Line(line);
        line.Format(_L8("display_pixels=%d,%d"), machine.iDisplaySizeInPixels.iWidth,
                    machine.iDisplaySizeInPixels.iHeight);
        aTrace.Line(line);
        line.Format(_L8("rom_version=%d.%d.%d"), TInt(machine.iRomVersion.iMajor),
                    TInt(machine.iRomVersion.iMinor), build);
        aTrace.Line(line);
        netbook = machine.iMachineName.FindF(KNetbook) != KErrNotFound
               && machine.iRomVersion.iMajor == 1 && machine.iRomVersion.iMinor == 5;
        }

    TInt kernelSize, userSize;
    TBuf8<64> kernelHash, userHash;
    TInt kernelResult = HashFile(aFs, KKernel, kernelSize, kernelHash);
    TInt userResult = HashFile(aFs, KEUser, userSize, userHash);
    aTrace.Value(_L8("ekern_read"), kernelResult);
    aTrace.Value(_L8("ekern_bytes"), kernelSize);
    TBuf8<96> line;
    line.Format(_L8("ekern_sha256=%S"), &kernelHash);
    aTrace.Line(line);
    aTrace.Value(_L8("euser_read"), userResult);
    aTrace.Value(_L8("euser_bytes"), userSize);
    line.Format(_L8("euser_sha256=%S"), &userHash);
    aTrace.Line(line);

    if (netbook && kernelResult == KErrNone && userResult == KErrNone)
        {
        for (TUint i = 0; i < sizeof(KProfiles)/sizeof(KProfiles[0]); ++i)
            {
            const TRomProfile& p = KProfiles[i];
            if (build == p.iBuild && kernelSize == p.iKernelBytes && userSize == p.iUserBytes
                    && kernelHash == TPtrC8(reinterpret_cast<const TUint8*>(p.iKernelHash))
                    && userHash == TPtrC8(reinterpret_cast<const TUint8*>(p.iUserHash)))
                {
                aMatchedBuild = build;
                aTrace.Value(_L8("matched_rom_build"), build);
                return aTrace.Error();
                }
            }
        }
    aTrace.Line(_L8("ROM_REJECTED"));
    return KErrNotSupported;
    }

#if PSIAUDIO_M1_CYCLES > 0
class TestChannel : public RPsiAudioDiag
    {
public:
    TInt OpenVersion(const TVersion& aVersion)
        {
        return DoCreate(KPsiAudioDiagName, aVersion, NULL, KNullUnit,
                        NULL, NULL, EOwnerThread);
        }
    TInt Control(TInt aFunction)
        {
        return Handle() ? DoControl(aFunction) : KErrBadHandle;
        }
    };

static TInt Check(Trace& aTrace, const TDesC8& aLabel, TInt aActual, TInt aExpected)
    {
    aTrace.Value(aLabel, aActual);
    return aActual == aExpected ? aTrace.Error() : KErrGeneral;
    }

static TInt FreeRam(Trace& aTrace)
    {
    TMemoryInfoV1Buf info;
    const TInt error = UserHal::MemoryInfo(info);
    aTrace.Value(_L8("memory_info"), error);
    if (error == KErrNone)
        aTrace.Value(_L8("free_ram_bytes"), info().iFreeRamInBytes);
    return error != KErrNone ? error : aTrace.Error();
    }

static TInt Exercise(Trace& aTrace)
    {
    TestChannel channel;
    TInt error = Check(aTrace, _L8("unopened_guard"), channel.Control(0), KErrBadHandle);
    RDevice device;
    if (error == KErrNone)
        error = Check(aTrace, _L8("device_open"), device.Open(KPsiAudioDiagName), KErrNone);
    if (error == KErrNone)
        {
        error = Check(aTrace, _L8("version_0_1_0"), device.QueryVersionSupported(TVersion(0,1,0)), ETrue);
        TBuf8<8> caps;
        caps.Append(TChar(1));
        device.GetCaps(caps);
        const TInt result = Check(aTrace, _L8("capability_bytes"), caps.Length(), 0);
        if (error == KErrNone)
            error = result;
        }
    if (device.Handle())
        device.Close();

    if (error == KErrNone)
        {
        TestChannel incompatible;
        error = Check(aTrace, _L8("incompatible_version"), incompatible.OpenVersion(TVersion(1,0,0)),
                      KErrNotSupported);
        if (incompatible.Handle())
            incompatible.Close();
        }
    if (error == KErrNone)
        error = Check(aTrace, _L8("channel_open"), channel.Open(), KErrNone);
    if (error == KErrNone)
        error = Check(aTrace, _L8("control_0"), channel.Control(0), KPsiAudioDiagConstant);
    if (error == KErrNone)
        error = Check(aTrace, _L8("unknown_control"), channel.Control(1), KErrNotSupported);
    if (error == KErrNone)
        {
        TestChannel second;
        error = Check(aTrace, _L8("second_channel_open"), second.Open(), KErrNone);
        if (error == KErrNone)
            error = Check(aTrace, _L8("second_channel_control"), second.Control(0), KPsiAudioDiagConstant);
        if (second.Handle())
            second.Close();
        }
    if (channel.Handle())
        channel.Close();
    if (error == KErrNone)
        error = Check(aTrace, _L8("closed_guard"), channel.Control(0), KErrBadHandle);
    return error;
    }

static TInt RunCycle(Trace& aTrace)
    {
    RDevice existing;
    TInt found = existing.Open(KPsiAudioDiagName);
    if (existing.Handle())
        existing.Close();
    TInt error = Check(aTrace, _L8("before_load_lookup"), found, KErrNotFound);
    if (error != KErrNone)
        return error;

    aTrace.Line(_L8("ABOUT_TO_LOAD"));
    if (aTrace.Error() != KErrNone)
        return aTrace.Error();
    TInt loaded = User::LoadLogicalDevice(KLddPath);
    aTrace.Value(_L8("load"), loaded);
    if (loaded != KErrNone)
        return loaded;

    error = aTrace.Error();
    if (error == KErrNone)
        error = Exercise(aTrace);
    aTrace.Line(_L8("ABOUT_TO_UNLOAD"));
    TInt freed = User::FreeLogicalDevice(KPsiAudioDiagName);
    aTrace.Value(_L8("unload"), freed);
    if (freed != KErrNone)
        return freed;

    TInt after = existing.Open(KPsiAudioDiagName);
    if (existing.Handle())
        existing.Close();
    TInt checked = Check(aTrace, _L8("after_unload_lookup"), after, KErrNotFound);
    return error == KErrNone ? checked : error;
    }

#if PSIAUDIO_M1_CYCLES == 50
static TBool PriorOncePassed(RFs& aFs, TInt aBuild)
    {
    RFile prior;
    if (prior.Open(aFs, KOnceLog, EFileRead | EFileShareReadersOnly) != KErrNone)
        return EFalse;
    TBuf8<2048> log;
    TInt size = 0;
    TInt error = prior.Size(size);
    if (error == KErrNone && size > 0 && size <= log.MaxLength())
        error = prior.Read(log, size);
    prior.Close();
    TBuf8<40> match;
    match.Format(_L8("matched_rom_build=%d\r\n"), aBuild);
    const TPtrC8 header(_L8("requested_cycles=1\r\n"));
    return error == KErrNone && size == log.Length() && size >= header.Length() + 10
        && log.Left(header.Length()) == header
        && log.Find(match) != KErrNotFound
        && log.Right(10) == _L8("result=0\r\n");
    }
#endif
#endif

static TInt Run(RFs& aFs, Trace& aTrace)
    {
    TInt matchedBuild = -1;
    TInt error = Fingerprint(aFs, aTrace, matchedBuild);
#if PSIAUDIO_M1_CYCLES > 0
    if (error != KErrNone)
        return error;
#if PSIAUDIO_M1_CYCLES == 50
    if (!PriorOncePassed(aFs, matchedBuild))
        {
        aTrace.Line(_L8("ONCE_PASS_REQUIRED"));
        return KErrNotReady;
        }
#endif
    TInt size;
    TBuf8<64> sha;
    TInt result = HashFile(aFs, KLddPath, size, sha);
    aTrace.Value(_L8("ldd_read"), result);
    aTrace.Value(_L8("ldd_bytes"), size);
    if (result != KErrNone || size != KAuditedLddSize || sha != KAuditedLddSha)
        {
        aTrace.Line(_L8("LDD_REJECTED"));
        return KErrNotSupported;
        }
    aTrace.Line(_L8("LDD_HASH_MATCH"));
    error = FreeRam(aTrace);
    for (TInt i = 1; error == KErrNone && i <= PSIAUDIO_M1_CYCLES; ++i)
        {
        aTrace.Value(_L8("cycle"), i);
        error = RunCycle(aTrace);
        TInt sample = FreeRam(aTrace);
        if (error == KErrNone)
            error = sample;
        }
#endif
    return error;
    }

GLDEF_C TInt E32Main()
    {
#if PSIAUDIO_M1_CYCLES == 0
    const TDesC& logName = KProbeLog;
#elif PSIAUDIO_M1_CYCLES == 1
    const TDesC& logName = KOnceLog;
#elif PSIAUDIO_M1_CYCLES == 50
    const TDesC& logName = KStressLog;
#else
#error Unsupported M1 cycle count
#endif
    RFs fs;
    TInt error = fs.Connect();
    if (error != KErrNone)
        return error;
    RFile log;
    error = log.Create(fs, logName, EFileWrite | EFileShareExclusive);
    if (error == KErrNone)
        {
        Trace trace(log);
        trace.Value(_L8("requested_cycles"), PSIAUDIO_M1_CYCLES);
        error = trace.Error() == KErrNone ? Run(fs, trace) : trace.Error();
        trace.Value(_L8("result"), error);
        if (error == KErrNone)
            error = trace.Error();
        log.Close();
        }
    fs.Close();
    return error;
    }
