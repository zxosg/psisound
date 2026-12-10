#include "diag_contract.h"
#include "netbook_r5_kernel_candidate.h"

class DPsiAudioDiagChannel : public DLogicalChannel
    {
public:
    DPsiAudioDiagChannel(DLogicalDevice* aDevice);

private:
    void DoCreateL(TInt aUnit, CBase* aPdd, const TDesC8* aInfo,
                   const TVersion& aVersion);
    void DoCancel(TInt aRequest);
    void DoRequest(TInt aRequest, TAny* a1, TAny* a2);
    TInt DoControl(TInt aFunction, TAny* a1, TAny* a2);
    };

class DPsiAudioDiagDevice : public DLogicalDevice
    {
public:
    DPsiAudioDiagDevice();

private:
    TInt Install();
    void GetCaps(TDes8& aCaps) const;
    DLogicalChannel* CreateL();
    };

static TVersion DiagVersion()
    {
    return TVersion(0, 1, 0);
    }

DPsiAudioDiagDevice::DPsiAudioDiagDevice()
    {
    iVersion = DiagVersion();
    iParseMask = 0;
    iUnitsMask = 0;
    }

TInt DPsiAudioDiagDevice::Install()
    {
    return SetName(&KPsiAudioDiagName);
    }

void DPsiAudioDiagDevice::GetCaps(TDes8& aCaps) const
    {
    aCaps.SetLength(0);
    }

DLogicalChannel* DPsiAudioDiagDevice::CreateL()
    {
    return new(ELeave) DPsiAudioDiagChannel(this);
    }

DPsiAudioDiagChannel::DPsiAudioDiagChannel(DLogicalDevice* aDevice)
    : DLogicalChannel(aDevice)
    {
    SetBehaviour(0);
    }

void DPsiAudioDiagChannel::DoCreateL(TInt, CBase*, const TDesC8*,
                                     const TVersion& aVersion)
    {
    if (!User::QueryVersionSupported(DiagVersion(), aVersion))
        User::Leave(KErrNotSupported);
    }

void DPsiAudioDiagChannel::DoCancel(TInt)
    {
    }

void DPsiAudioDiagChannel::DoRequest(TInt aRequest, TAny*, TAny*)
    {
    // The behaviour mask disables async dispatch. Keep the defensive
    // implementation within the four status slots defined by the kernel.
    if (aRequest >= 0 && aRequest < 4)
        Complete(aRequest, KErrNotSupported);
    }

TInt DPsiAudioDiagChannel::DoControl(TInt aFunction, TAny*, TAny*)
    {
    if (aFunction == EPsiAudioDiagReadConstant)
        return KPsiAudioDiagConstant;
    return KErrNotSupported;
    }

EXPORT_C DLogicalDevice* CreateLogicalDevice()
    {
    return new DPsiAudioDiagDevice;
    }

GLDEF_C TInt E32Dll(TDllReason)
    {
    return KErrNone;
    }
