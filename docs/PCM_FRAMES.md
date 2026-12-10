# Native PCM packing

The outputs here are the numerical words written by the CPU to the data-register address. Wire alignment, treatment of bits outside a 14-bit frame, DAC precision, and DMA store representation require their own evidence.

## Verified conversion

The EPOC IRQ reads the table pointer from a literal at `0x502979f8` in Build 450 and `0x502942a8` in Build 254. Each image contains 512 identical bytes with SHA-256 `77ae8baceb89e1d3116e5e60b93c75762e5a6ad13a5759b2a1c505beb2f974b5`. Every signed 16-bit table entry equals the conventional G.711 A-law reconstruction value divided by four. The extraction script can write those bytes to a scratch file. The vectors and generator use the calculated table.

- **EPOC** — `word = ((D(current) << 3) & 0xffff) | (D(next) < 0 ? 4 : 0)`. In the first term, the ARM pair `lsl #19; lsr #16` keeps the low 13 decoded bits and places them at bits 3–15. The next code is loaded from `[r1, #1]` at `0x50297ad0`, and bit 7 of the high byte of its decoded table entry reaches Z through `lsrs #7`. `orrne #4` sets bit 2 of the current output word.
- **SavaJe** — `word = ((current_pcm16 << 1) & 0xfff8) | (next_pcm16 < 0 ? 4 : 0)`. File offsets `0x3abd4–0x3ac08` use the preceding sample held in `r7` for the value bits, and the newer sample held in `r6` for bit 2. `str r2, [r5, #0x6c]` stores the word before rotating the sample registers. The mask at file offset `0x3ad88` is data. The loop initializes the two sample registers to zero before entering the stream path.

With a PCM16 sample equal to `4 * D(code)` these expressions agree for all 65,536 pairs of A-law codes. This explains why preserving one sample of lookahead matters even when the API receives linear PCM.

## Buffer edges

EPOC's native refill requests eight bytes into PDD offsets `+0x55..+0x5c`. Before refilling, it copies the previous `+0x5c` into `+0x54`. A full refill sends the carry and the first seven new bytes, then uses the eighth as carry on the next full refill. `+0x5c` is seeded with code 0 on native playback startup. The raw LDD callback can lower the returned count when its buffer runs short. The PDD still copies fixed slot `+0x5c` on refill, so short or empty returns and retained slots require separate trace coverage before reproducing native end-of-stream behavior. The empty branch uses a `0x55` fill path and a completion callback. The proposed host vectors use explicit terminal lookahead. They also show a full buffer boundary with a negative next sample.

| Illustrative pair | EPOC CPU word | SavaJe CPU word for the same decoded PCM |
| --- | --- | --- |
| `d5, d5` (positive A-law silence) | `0x0010` | `0x0010` |
| `d5, 55` (negative next sample) | `0x0014` | `0x0014` |
| `55, 55` (negative A-law silence) | `0xfff4` | `0xfff4` |
| `aa, aa` (positive A-law full scale) | `0xfc00` | `0xfc00` |
| `2a, 2a` (negative A-law full scale) | `0x0404` | `0x0404` |
| Linear PCM `0, 0` | — | `0x0000` |

The [golden vectors](../research/logs/pcm-golden-vectors.json) cover silence, full scale, small amplitudes, sign transitions, walking bits and the full refill boundary. Run `python3 -B research/scripts/pcm_frames.py` to regenerate the JSON.

Both native setup sequences encode 14 data bits, frame-format field 1 and divisor field 15 for nominal 8 kHz. SavaJe additionally maps nominal rates 11025, 16000, 22050, 32000 and 44100 to divisor fields 11, 7, 5, 3 and 2. Nominal labels are firmware inputs. Capture or a verified clock source is needed for measured rates.
