#!/usr/bin/env python3
"""Model the native CPU store words. The caller supplies sample lookahead."""

import argparse
import json


def decode_alaw_rom(code):
    """EPOC table values equal conventional G.711 A-law decoded PCM / 4."""
    if not 0 <= code <= 255:
        raise ValueError("A-law code must be a byte")
    fields = code ^ 0x55
    exponent = (fields >> 4) & 7
    value = ((fields & 15) << 4) + (8 if exponent == 0 else 0x108)
    if exponent > 1:
        value <<= exponent - 1
    return (value if fields & 0x80 else -value) // 4


def epoc_word(current_code, next_code):
    return ((decode_alaw_rom(current_code) << 3) & 0xffff) | (
        4 if decode_alaw_rom(next_code) < 0 else 0
    )


def savaje_word(current_pcm, next_pcm):
    if any(not -32768 <= value <= 32767 for value in (current_pcm, next_pcm)):
        raise ValueError("PCM sample must be signed 16-bit")
    return ((current_pcm << 1) & 0xfff8) | (4 if next_pcm < 0 else 0)


def words_with_lookahead(samples, last_lookahead, pack):
    """Use the first sample of the next chunk when a chunk ends midstream."""
    following = (*samples[1:], last_lookahead)
    return [f"0x{pack(a, b):04x}" for a, b in zip(samples, following)]


def vectors():
    epoc = {
        "positive_alaw_silence": [0xd5, 0xd5],
        "negative_alaw_silence": [0x55, 0x55],
        "positive_full_scale": [0xaa, 0xaa],
        "negative_full_scale": [0x2a, 0x2a],
        "small_and_sign_transitions": [0xd4, 0x54, 0xd4, 0xd4, 0x54, 0x54],
        "full_refill_boundary": [0xd5] * 8 + [0x55, 0xd5],
    }
    linear = {
        "exact_zero": [0, 0],
        "pcm_endpoints": [32767, 32767, -32768, -32768, 0],
        "small_and_sign_transitions": [0, -1, 0, 1, -4, 4, -8, 8],
        "walking_bits": [1 << bit for bit in range(15)],
        "full_refill_boundary": [8] * 8 + [-8, 8],
    }
    result = {
        "representation": "Numerical CPU store words, not observed wire frames or DMA halfwords.",
        "terminal_lookahead": {"epoc_alaw": "0xd5", "savaje_pcm16": 0},
        "terminal_policy": "Explicit host vector convention. Native short/refill paths may use retained bytes.",
        "epoc_alaw": {},
        "savaje_pcm16": {},
    }
    for name, codes in epoc.items():
        result["epoc_alaw"][name] = {
            "codes": [f"0x{code:02x}" for code in codes],
            "decoded": [decode_alaw_rom(code) for code in codes],
            "cpu_words": words_with_lookahead(codes, 0xd5, epoc_word),
        }
    for name, samples in linear.items():
        result["savaje_pcm16"][name] = {
            "samples": samples,
            "cpu_words": words_with_lookahead(samples, 0, savaje_word),
        }
    return result


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(vectors(), indent=2))
