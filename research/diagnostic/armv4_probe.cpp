extern "C" int CallArmCallback(int (*aCallback)(int), int aArgument)
    {
    return aCallback(aArgument) + 1;
    }

extern "C" int ReadSignedHalfword(const short* aSample)
    {
    return *aSample;
    }

extern "C" unsigned long long MultiplyWords(unsigned int aLeft, unsigned int aRight)
    {
    return (unsigned long long)aLeft * aRight;
    }
