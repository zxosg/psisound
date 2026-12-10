#ifndef PSIAUDIO_DIAG_CONTRACT_H
#define PSIAUDIO_DIAG_CONTRACT_H

#include <e32std.h>

_LIT(KPsiAudioDiagName, "PsiAudioDiag");

enum TPsiAudioDiagControl
    {
    EPsiAudioDiagReadConstant = 0
    };

const TInt KPsiAudioDiagConstant = 0x5053;

class RPsiAudioDiag : public RBusLogicalChannel
    {
public:
    // The operator's user-mode preflight must approve the device before loading
    // the driver. This interface is for a future, already-loaded diagnostic.
    TInt Open()
        {
        return DoCreate(KPsiAudioDiagName, TVersion(0, 1, 0), NULL,
                        KNullUnit, NULL, NULL, EOwnerThread);
        }
    TInt ReadConstant()
        {
        return DoControl(EPsiAudioDiagReadConstant);
        }
    };

#endif
