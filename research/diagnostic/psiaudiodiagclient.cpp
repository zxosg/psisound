#include "diag_contract.h"

GLDEF_C TInt E32Main()
    {
    // This client opens an existing channel only. Driver loading and target
    // use require the separately approved M1 preflight.
    RPsiAudioDiag driver;
    TInt result = driver.Open();
    if (result != KErrNone)
        return result;
    result = driver.ReadConstant();
    driver.Close();
    if (result == KPsiAudioDiagConstant)
        return KErrNone;
    return result < 0 ? result : KErrCorrupt;
    }
