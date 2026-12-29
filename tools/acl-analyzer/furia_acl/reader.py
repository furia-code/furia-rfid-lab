"""Read-only card identification and access bytes through a Proxmark3 client.

Only the fixed commands below are ever sent. Keys and block data in the client
output are never returned. The identifier is returned to the in-memory session
only, which masks it. Nothing is logged or saved.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import threading

from .core import analyze

SECTORS = 16
FACTORY_KEY = "F" * 12  # Public factory default. No other key is tried.
IDENTIFY = ("hw ping", "hf 14a reader --skip")
READ = ("hw ping",) + tuple(
    f"hf mf rdbl --blk {sector * 4 + 3} -a -k {FACTORY_KEY}" for sector in range(SECTORS)
) + ("hf 14a reader --skip",)  # Identify again: the tag must still be the same.
CLASSIC_1K_SAK = {"08", "88"}
USB_IDS = ("VID_9AC4&PID_4B8F",)
TIMEOUT = 25

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_UID = re.compile(r"^\[\+\]\s+UID:\s+((?:[0-9A-Fa-f]{2}\s+){3,9}[0-9A-Fa-f]{2})\b", re.M)
_ATQA = re.compile(r"^\[\+\]\s+ATQA:\s+([0-9A-Fa-f]{2}) ([0-9A-Fa-f]{2})\b", re.M)
_SAK = re.compile(r"^\[\+\]\s+SAK:\s+([0-9A-Fa-f]{2})\b", re.M)
_FAMILIES = {
    "00": ("ultralight_ntag", "Possibly MIFARE Ultralight or NTAG"),
    "08": ("classic_1k", "MIFARE Classic 1K compatible"),
    "88": ("classic_1k", "MIFARE Classic 1K compatible"),
    "09": ("mini", "MIFARE Mini compatible"),
    "18": ("classic_4k", "MIFARE Classic 4K compatible"),
}
_COMMAND = re.compile(r"pm3 --> hf mf rdbl --blk (\d+)\b")
# Six bytes, the three access bytes, seven bytes. Only the middle group is captured.
_TRAILER = re.compile(
    r"^\[=\]\s+(\d+) \| (?:[0-9A-Fa-f]{2} ){6}((?:[0-9A-Fa-f]{2} ){3})(?:[0-9A-Fa-f]{2} ){6}[0-9A-Fa-f]{2}\b")
_lock = threading.Lock()


class ReaderError(Exception):
    """Expected failure. The code is safe to show; no client output is included."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def find_client(path=None):
    path = path or os.environ.get("FURIA_PM3_CLIENT")
    found = shutil.which(path or "proxmark3")
    if not found:
        raise ReaderError("client_missing")
    return found


def find_port(port=None):
    port = port or os.environ.get("FURIA_PM3_PORT")
    if port:
        if not re.fullmatch(r"COM\d{1,3}|/dev/[A-Za-z0-9._/-]+", port):
            raise ReaderError("port_missing")
        return port
    ports = _windows_ports() if sys.platform == "win32" else sorted(
        p for p in glob.glob("/dev/serial/by-id/*") if "proxmark" in p.lower())
    if not ports:
        raise ReaderError("port_missing")
    return ports[0]


def _windows_ports():
    import winreg

    def values(key):
        return [winreg.EnumValue(key, i)[1] for i in range(winreg.QueryInfoKey(key)[1])]

    ports = []
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as key:
            present = set(values(key))
    except OSError:
        return ports
    for usb_id in USB_IDS:
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                rf"SYSTEM\CurrentControlSet\Enum\USB\{usb_id}") as root:
                for i in range(winreg.QueryInfoKey(root)[0]):
                    name = winreg.EnumKey(root, i) + r"\Device Parameters"
                    try:
                        with winreg.OpenKey(root, name) as key:
                            port = winreg.QueryValueEx(key, "PortName")[0]
                    except OSError:
                        continue
                    if port in present:
                        ports.append(port)
        except OSError:
            continue
    return ports


def run_client(client, port, commands):
    """Run fixed commands without a shell, history, preferences or session log."""
    try:
        done = subprocess.run(
            [client, port, "--incognito", "-c", "; ".join(commands)],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=TIMEOUT, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise ReaderError("timeout") from None
    except OSError:
        raise ReaderError("client_missing") from None
    return _ANSI.sub("", done.stdout.decode("utf-8", "replace"))


def _session(run, client, port, commands):
    # The first command of a session is sometimes lost, so check it and retry once.
    for _ in range(2):
        output = run(client, port, commands)
        if "Ping response received" in output:
            return output
    raise ReaderError("no_response")


def parse_access(output):
    """Map sector number to access bytes, ignoring everything else."""
    found, expected = {}, None
    for line in output.splitlines():
        command = _COMMAND.search(line)
        if command:
            expected = int(command.group(1))
            continue
        row = _TRAILER.match(line)
        if row and expected is not None and int(row.group(1)) == expected and expected % 4 == 3:
            found[expected // 4] = row.group(2).replace(" ", "").upper()
    return found


def parse_identity(output):
    """Return the UID, ATQA and SAK, or None when no complete tag answer is present."""
    uid, atqa, sak = (pattern.search(output) for pattern in (_UID, _ATQA, _SAK))
    if not (uid and atqa and sak):
        return None
    value = "".join(uid.group(1).split()).upper()
    if len(value) not in (8, 14, 20):  # ISO 14443-A: 4, 7 or 10 bytes.
        return None
    return {"uid": value, "atqa": " ".join(atqa.groups()).upper(), "sak": sak.group(1).upper()}


def is_random_uid(uid):
    """ISO 14443-3 reserves 4-byte UIDs starting with 08 for random identifiers."""
    return len(uid) == 8 and uid.startswith("08")


def technology(sak):
    """Infer the family from SAK. This is a hint, not proof of the chip or its origin."""
    code, name = _FAMILIES.get(sak, ("iso14443_4", "ISO 14443-4 card, type not determined")
                               if int(sak, 16) & 0x20 else ("unknown", "Not determined"))
    return {"protocol": "ISO 14443-A, 13.56 MHz", "code": code, "family": name, "basis": "Inferred from SAK"}


def _check_same_tag(before, after):
    if not after:
        raise ReaderError("card_removed")
    fields = ("atqa", "sak") if is_random_uid(before["uid"]) else ("uid", "atqa", "sak")
    if any(before[f] != after[f] for f in fields):
        raise ReaderError("card_changed")


def read_card(client=None, port=None, run=run_client):
    """Identify the tag, then read access bytes only from a Classic 1K compatible one."""
    if not _lock.acquire(blocking=False):
        raise ReaderError("busy")
    try:
        client, port = find_client(client), find_port(port)
        card = parse_identity(_session(run, client, port, IDENTIFY))
        if not card:
            raise ReaderError("no_card")
        if card["sak"] not in CLASSIC_1K_SAK:
            return {**card, "sectors": []}  # Identification only: no key is tried.
        output = _session(run, client, port, READ)
        _check_same_tag(card, parse_identity(output))
        access = parse_access(output)
    finally:
        _lock.release()
    return {
        **card,
        "sectors": [{"sector": n, "read": n in access,
                     "analysis": analyze(access[n]) if n in access else None}
                    for n in range(SECTORS)],
    }
