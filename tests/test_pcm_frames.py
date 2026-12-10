import importlib.util
from pathlib import Path
import unittest


script = Path(__file__).resolve().parents[1] / "research/scripts/pcm_frames.py"
spec = importlib.util.spec_from_file_location("pcm_frames", script)
pcm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pcm)


class PcmFrameTests(unittest.TestCase):
    def test_silence_and_scale(self):
        for a, b, expected in [(0xd5, 0xd5, 0x0010), (0x55, 0x55, 0xfff4),
                               (0xaa, 0xaa, 0xfc00), (0x2a, 0x2a, 0x0404)]:
            self.assertEqual(pcm.epoc_word(a, b), expected)
        self.assertEqual(pcm.savaje_word(0, 0), 0)
        self.assertEqual(pcm.savaje_word(32767, -32768), 0xfffc)

    def test_adjacent_sign_changes_only_bit_two(self):
        for sample in range(256):
            self.assertEqual(pcm.epoc_word(sample, 0x55) ^ pcm.epoc_word(sample, 0xd5), 4)
        self.assertEqual(pcm.savaje_word(0, -1) ^ pcm.savaje_word(0, 0), 4)

    def test_epoc_and_savaje_agree_on_exact_decoded_values(self):
        for current in range(256):
            for following in range(256):
                self.assertEqual(pcm.epoc_word(current, following), pcm.savaje_word(
                    pcm.decode_alaw_rom(current) * 4, pcm.decode_alaw_rom(following) * 4
                ))

    def test_chunk_boundary_preserves_next_sign(self):
        block = [0xd5] * 8
        self.assertEqual(pcm.words_with_lookahead(block, 0x55, pcm.epoc_word)[-1],
                         "0x0014")
        self.assertEqual(pcm.words_with_lookahead(block, 0xd5, pcm.epoc_word)[-1],
                         "0x0010")


if __name__ == "__main__":
    unittest.main()
