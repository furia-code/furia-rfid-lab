"""Read-only access to MIFARE Classic 1K access bytes through a Proxmark3 client.

Only the fixed commands below are ever sent. Identifiers, keys and block data
in the client output are never returned, logged or saved.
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
    f"hf mf rdbl --blk {sector * 4 + 3} -a -k {FACTORY_KEY}" for sector in range(SECTORS))
CLASSIC_1K_SAK = {"08", "88"}
USB_IDS = ("VID_9AC4&PID_4B8F",)
TIMEOUT = 25

_ANSI = re.compile(r"\x1b\[[0-9;]*m")
_SAK = re.compile(r"\bSAK:\s*([0-9A-Fa-f]{2})\b")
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


def read_card(client=None, port=None, run=run_client):
    """Identify the tag, then read access bytes only from a Classic 1K compatible one."""
    if not _lock.acquire(blocking=False):
        raise ReaderError("busy")
    try:
        client, port = find_client(client), find_port(port)
        sak = _SAK.search(_session(run, client, port, IDENTIFY))
        if not sak:
            raise ReaderError("no_card")
        if sak.group(1).upper() not in CLASSIC_1K_SAK:
            raise ReaderError("unsupported")
        access = parse_access(_session(run, client, port, READ))
    finally:
        _lock.release()
    return {
        "card": "MIFARE Classic 1K compatible",
        "sectors": [{"sector": n, "read": n in access,
                     "analysis": analyze(access[n]) if n in access else None}
                    for n in range(SECTORS)],
    }
