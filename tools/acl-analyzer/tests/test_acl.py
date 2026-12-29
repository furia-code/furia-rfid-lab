import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from furia_acl import analyze, compare


def encode_for_test(codes):
    """Construct test vectors from independent bit-position definitions."""
    bits = [0, 0, 0]
    for index, code in enumerate(codes):
        for bit, direct, complement in zip(
            map(int, code), ((1, 4), (2, 0), (2, 4)), ((0, 0), (0, 4), (1, 0))
        ):
            byte, shift = direct
            bits[byte] |= bit << (index + shift)
            byte, shift = complement
            bits[byte] |= (1 - bit) << (index + shift)
    return bytes(bits).hex()


class DecoderTests(unittest.TestCase):
    def test_transport(self):
        r = analyze("FF0780")
        self.assertTrue(r["valid"])
        self.assertEqual([b["condition"] for b in r["conditions"]], ["000"]*3 + ["001"])
        self.assertEqual(set(r["conditions"][0]["nominal"].values()), {"AB"})
        self.assertEqual(set(r["conditions"][0]["authentication_adjusted"].values()), {"A"})

    def test_invalid(self):
        r = analyze("FE0780")
        self.assertFalse(r["valid"])
        self.assertEqual(r["redundancy"], {"C1": False, "C2": True, "C3": True})
        self.assertEqual(r["conditions"], [])

    def test_read_only(self):
        r = analyze("0F078F")
        self.assertTrue(r["valid"])
        self.assertEqual([b["condition"] for b in r["conditions"]], ["010"]*3 + ["011"])
        self.assertEqual(r["conditions"][0]["nominal"],
                         {"read": "AB", "write": "-", "increment": "-", "decrement_transfer_restore": "-"})
        self.assertEqual(r["conditions"][3]["nominal"]["write_access"], "B")

    def test_all_4096_valid_patterns(self):
        codes = [f"{i:03b}" for i in range(8)]
        for pattern in itertools.product(codes, repeat=4):
            r = analyze(encode_for_test(pattern))
            self.assertTrue(r["valid"])
            self.assertEqual(tuple(b["condition"] for b in r["conditions"]), pattern)

    def test_single_bit_corruptions(self):
        for acl in ("FF0780", "0F078F"):
            for i in range(24):
                r = analyze(f"{int(acl, 16) ^ (1 << i):06X}")
                self.assertFalse(r["valid"])
                self.assertFalse(r["conditions"])

    def test_input_validation(self):
        for value in ("", "FF07", "FF078000", "ZZ0780", "FF\n07 80", "0xFF0780", None):
            with self.assertRaises(ValueError):
                analyze(value)
        self.assertEqual(analyze("ff 07 80"), analyze("FF0780"))

    def test_key_a_is_never_readable(self):
        for i in range(8):
            trailer = analyze(encode_for_test(["000"]*3 + [f"{i:03b}"]))["conditions"][3]
            self.assertEqual(trailer["nominal"]["read_a"], "-")
        transport = analyze(encode_for_test(["000"]*4))["conditions"][3]["nominal"]
        self.assertEqual(transport["write_a"], "A")

    def test_compare(self):
        self.assertEqual(len(compare(analyze("FF0780"), analyze("0F078F"))["changes"]), 4)
        self.assertFalse(compare(analyze("FF0780"), analyze("FE0780"))["comparable"])
        self.assertEqual(compare(analyze("FF0780"), analyze("FF0780"))["changes"], [])


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-m", "furia_acl", *args],
                              capture_output=True, text=True)

    def test_json_compare(self):
        p = self.run_cli("FF0780", "0F078F", "--format", "json")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(len(json.loads(p.stdout)["comparison"]["changes"]), 4)

    def test_invalid_exit(self):
        p = self.run_cli("FE0780", "--format", "json")
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["analyses"][0]["conditions"], [])

    def test_text_report_in_limited_encodings(self):
        for encoding in ("ascii", "cp850"):
            with self.subTest(encoding=encoding):
                p = subprocess.run([sys.executable, "-m", "furia_acl", "FF0780", "0F078F"],
                                   capture_output=True, text=True,
                                   env={**os.environ, "PYTHONIOENCODING": encoding})
                self.assertEqual(p.returncode, 0, p.stderr)

    def test_export_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            dest = Path(d) / "report.json"
            args = ("FF0780", "--format", "json", "--output", str(dest))
            self.assertEqual(self.run_cli(*args).returncode, 0)
            original = dest.read_bytes()
            self.assertEqual(self.run_cli(*args).returncode, 2)
            self.assertEqual(dest.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
