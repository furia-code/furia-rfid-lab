"""Decode three ACL bytes, without communicating with any RFID device."""
import re

DATA_FIELDS = ("read", "write", "increment", "decrement_transfer_restore")
TRAILER_FIELDS = ("read_a", "write_a", "read_access", "write_access", "read_b", "write_b")
# Permission symbols refer to authentication roles, not key values.
# Based on NXP MF1S50yyX/V1, tables 7 and 8.
N = "-"
DATA = {
    "000": ("AB", "AB", "AB", "AB"),
    "001": ("AB", N, N, "AB"),
    "010": ("AB", N, N, N),
    "011": ("B", "B", N, N),
    "100": ("AB", "B", N, N),
    "101": ("B", N, N, N),
    "110": ("AB", "B", "B", "AB"),
    "111": (N, N, N, N),
}
TRAILER = {
    "000": (N, "A", "A", N, "A", "A"),
    "001": (N, "A", "A", "A", "A", "A"),
    "010": (N, N, "A", N, "A", N),
    "011": (N, "B", "AB", "B", N, "B"),
    "100": (N, "B", "AB", N, N, "B"),
    "101": (N, N, "AB", "B", N, N),
    "110": (N, N, "AB", N, N, N),
    "111": (N, N, "AB", N, N, N),
}


def analyze(value):
    """Return JSON-compatible structure. Invalid redundancy suppresses rights."""
    if not isinstance(value, str) or not re.fullmatch(
        r"(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{2}(?: [0-9a-fA-F]{2}){2})", value
    ):
        raise ValueError("Expected exactly three hex bytes, e.g. FF0780 or FF 07 80")
    raw = bytes.fromhex(value)
    x, y, z = raw
    c = (y >> 4, z & 15, z >> 4)
    inverse = (x & 15, x >> 4, y & 15)
    checks = {f"C{i+1}": (a ^ b) == 15 for i, (a, b) in enumerate(zip(c, inverse))}
    result = {
        "acl": raw.hex().upper(),
        "bits": [format(b, "08b") for b in raw],
        "valid": all(checks.values()),
        "redundancy": checks,
        "conditions": [],
        "warnings": [],
        "scope": "MIFARE Classic 1K sector; relative block indices",
    }
    if not result["valid"]:
        result["warnings"].append("Invalid complementary bits. No permissions inferred.")
        return result
    codes = ["".join(str((v >> i) & 1) for v in c) for i in range(4)]
    readable_b = TRAILER[codes[3]][4] != N
    for i, code in enumerate(codes):
        trailer = i == 3
        nominal = dict(zip(TRAILER_FIELDS if trailer else DATA_FIELDS,
                           TRAILER[code] if trailer else DATA[code]))
        effective = {k: (v.replace("B", "") or N) if readable_b else v
                     for k, v in nominal.items()}
        result["conditions"].append({
            "block": i,
            "type": "trailer" if trailer else "data",
            "condition": code,
            "nominal": nominal,
            "authentication_adjusted": effective,
        })
    if readable_b:
        result["warnings"].append("Readable Key B is not an authentication role in this sector.")
    result["warnings"].append("Manufacturer block (absolute block 0) has additional read-only restrictions.")
    result["warnings"].append("Value operations also require appropriate block format. No physical tag verified.")
    return result


def compare(left, right):
    """Compare two analyzed inputs, withholding permission changes if invalid."""
    if not left["valid"] or not right["valid"]:
        return {"comparable": False, "changes": []}
    changes = []
    for a, b in zip(left["conditions"], right["conditions"]):
        if a != b:
            changes.append({"block": a["block"], "before": a, "after": b})
    return {"comparable": True, "changes": changes}
