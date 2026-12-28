import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    "check_public", Path(__file__).resolve().parents[1] / "scripts/check_public.py")
check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check)

class PublicChecks(unittest.TestCase):
    def test_clean_text(self):
        self.assertEqual(check.scan_text("AT91SAM7S512, 512 KiB; CRC verified"), [])

    def test_local_path(self):
        self.assertIn("local path", check.scan_text("C:" + "/Users/" + "example/file"))

    def test_token(self):
        self.assertIn("GitHub token", check.scan_text("gh" + "p_" + "X" * 30))

    def test_raw_identifier(self):
        self.assertIn("raw tag identifier", check.scan_text("UID: " + "AB " * 4))

    def test_raw_identifier_in_context(self):
        spaced, compact = " ".join(["AB"] * 4), "AB" * 4
        for text in ("The card UID was " + spaced + " today", "- **UID:** `" + compact + "`",
                     "| UID | 0x" + compact + " |", "| Card | " + spaced + " |",
                     "CSN = " + ":".join(["0A"] * 7)):
            with self.subTest(text=text):
                self.assertIn("raw tag identifier", check.scan_text(text))

    def test_identifier_false_positives(self):
        for text in ("Never publish the actual UID, customer data or keys.", "28 December 2026",
                     "2026-12-28", "ATQA 00 04, SAK 08", "UID matched in 7 of 7 reads",
                     "commit " + "ab" * 20):
            with self.subTest(text=text):
                self.assertEqual(check.scan_text(text), [])

    def test_email(self):
        self.assertIn("email address", check.scan_text("demo" + "@" + "example.invalid"))

    def test_unexpected_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "firmware.bin").write_bytes(b"test")
            self.assertIn("Unexpected file: firmware.bin", check.validate(path))

    def test_package(self):
        self.assertEqual(check.validate(check.ROOT), [])
