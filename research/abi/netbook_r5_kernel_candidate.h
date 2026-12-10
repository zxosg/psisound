#ifndef PSIAUDIO_NETBOOK_R5_KERNEL_CANDIDATE_H
#define PSIAUDIO_NETBOOK_R5_KERNEL_CANDIDATE_H

// Research declarations for old GCC PE/ARM. Check generated layout and
// resolved imports against the pinned ROM before using a compiled driver.
#include <e32base.h>

class DLogicalChannel;

class DLogicalDevice : public CObject
    {
public:
    IMPORT_C DLogicalDevice();
    IMPORT_C virtual ~DLogicalDevice();
    IMPORT_C virtual TInt Remove();
    IMPORT_C virtual TBool QueryVersionSupported(const TVersion&) const;
    IMPORT_C virtual TBool IsAvailable(TInt, const TDesC8*, const TDesC8*) const;
    virtual TInt Install() = 0;
    virtual void GetCaps(TDes8&) const = 0;
    virtual DLogicalChannel* CreateL() = 0;

protected:
    TVersion iVersion;   // 0x14
    TUint iParseMask;    // 0x18
    TUint iUnitsMask;    // 0x1c
    TUint iReserved;     // 0x20, meaning unresolved
    TInt iOpenChannels;  // 0x24
    };

class DLogicalChannel : public CObject
    {
public:
    IMPORT_C DLogicalChannel(DLogicalDevice*);
    IMPORT_C virtual ~DLogicalChannel();
    IMPORT_C virtual void Close();

protected:
    virtual void DoCancel(TInt aRequest) = 0;
    virtual void DoRequest(TInt aRequest, TAny* a1, TAny* a2) = 0;
    IMPORT_C virtual void DoCreateL(TInt, CBase*, const TDesC8*, const TVersion&);
    IMPORT_C virtual TInt DoControl(TInt, TAny*, TAny*);
    IMPORT_C void SetBehaviour(TUint aMask);
    IMPORT_C void Complete(TInt aRequest, TInt aResult);

private:
    TAny* iClientThread;           // 0x14
    TRequestStatus* iStatuses[4];  // 0x18
    TUint iBehaviour;              // 0x28
    DLogicalDevice* iDevice;       // 0x2c
    };

typedef char TPsiDeviceSizeCheck[sizeof(DLogicalDevice) == 0x28 ? 1 : -1];
typedef char TPsiChannelSizeCheck[sizeof(DLogicalChannel) == 0x30 ? 1 : -1];

#endif
