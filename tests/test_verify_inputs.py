import importlib.util
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "research/scripts/verify_inputs.py"
SPEC = importlib.util.spec_from_file_location("verify_inputs", SCRIPT)
verify_inputs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify_inputs)


class VerifyInputsTests(unittest.TestCase):
    def test_hash_matches_expected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.bin"
            path.write_bytes(b"psiaudio")
            digest = verify_inputs.sha256_file(path)
            row = verify_inputs.record("input.bin", path, digest, "test")
            self.assertEqual(row["status"], "MATCH")
            self.assertEqual(row["size_bytes"], 8)

    def test_hash_mismatch_is_not_hidden(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.bin"
            path.write_bytes(b"psiaudio")
            row = verify_inputs.record("input.bin", path, "0" * 64, "test")
            self.assertEqual(row["status"], "MISMATCH")

    def test_missing_input_is_reported(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.bin"
            row = verify_inputs.record("missing.bin", path, "0" * 64, "test")
            self.assertEqual(row["status"], "MISSING")
            self.assertIsNone(row["actual_sha256"])


if __name__ == "__main__":
    unittest.main()
