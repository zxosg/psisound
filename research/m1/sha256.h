#ifndef PSIAUDIO_M1_SHA256_H
#define PSIAUDIO_M1_SHA256_H

// SHA-256 for the bounded M1 inputs (at most one MiB per file).
class Sha256
    {
    typedef unsigned int Word;
    typedef char Require32BitWords[sizeof(Word) == 4 ? 1 : -1];
    Word state[8];
    Word size;
    unsigned int used;
    unsigned char block[64];

    static Word Ror(Word x, unsigned int n)
        {
        return (x >> n) | (x << (32 - n));
        }

    void Compress()
        {
        static const Word K[64] = {
            0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
            0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
            0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
            0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
            0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
            0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
            0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
            0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
        };
        Word w[64];
        unsigned int i;
        for (i = 0; i < 16; ++i)
            {
            const unsigned char* p = block + 4*i;
            w[i] = (Word(p[0]) << 24) | (Word(p[1]) << 16) | (Word(p[2]) << 8) | p[3];
            }
        for (; i < 64; ++i)
            {
            Word x = w[i-15], y = w[i-2];
            w[i] = w[i-16] + (Ror(x,7) ^ Ror(x,18) ^ (x>>3))
                 + w[i-7] + (Ror(y,17) ^ Ror(y,19) ^ (y>>10));
            }
        Word a=state[0], b=state[1], c=state[2], d=state[3];
        Word e=state[4], f=state[5], g=state[6], h=state[7];
        for (i = 0; i < 64; ++i)
            {
            Word t1 = h + (Ror(e,6) ^ Ror(e,11) ^ Ror(e,25))
                    + ((e & f) ^ (~e & g)) + K[i] + w[i];
            Word t2 = (Ror(a,2) ^ Ror(a,13) ^ Ror(a,22)) + ((a & b) ^ (a & c) ^ (b & c));
            h=g; g=f; f=e; e=d+t1; d=c; c=b; b=a; a=t1+t2;
            }
        state[0]+=a; state[1]+=b; state[2]+=c; state[3]+=d;
        state[4]+=e; state[5]+=f; state[6]+=g; state[7]+=h;
        }

public:
    Sha256() : size(0), used(0)
        {
        state[0]=0x6a09e667; state[1]=0xbb67ae85; state[2]=0x3c6ef372; state[3]=0xa54ff53a;
        state[4]=0x510e527f; state[5]=0x9b05688c; state[6]=0x1f83d9ab; state[7]=0x5be0cd19;
        }

    void Update(const unsigned char* p, unsigned int n)
        {
        size += n;
        while (n--)
            {
            block[used++] = *p++;
            if (used == 64)
                {
                Compress();
                used = 0;
                }
            }
        }

    void Hex(unsigned char hex[64])
        {
        static const unsigned char digits[] = "0123456789abcdef";
        Word bitLength = size * 8;
        unsigned char pad[64] = {128};
        unsigned int padding = used < 56 ? 56-used : 120-used;
        Update(pad, padding);
        unsigned char length[8] = {0,0,0,0,0,0,0,0};
        for (unsigned int j = 0; j < 4; ++j)
            length[7-j] = static_cast<unsigned char>(bitLength >> (j*8));
        Update(length, 8);
        for (unsigned int i = 0; i < 64; ++i)
            hex[i] = digits[(state[i/8] >> (28-(i%8)*4)) & 15];
        }
    };

#endif
