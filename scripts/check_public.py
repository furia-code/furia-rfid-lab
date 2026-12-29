"""Check the initial public release manifest and common sensitive patterns."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = frozenset("""
.gitignore
.github/pull_request_template.md
.github/workflows/check.yml
AGENTS.md
CONTRIBUTING.md
DISCLAIMER.md
LICENSE
TRADEMARKS.md
README.md
README.pt-BR.md
ROADMAP.md
PUBLISH.md
docs/PROJECT_BRIEF.md
docs/AI_PROJECT_RULES.md
docs/ARCHITECTURE.md
docs/TEST_STRATEGY.md
docs/decisions/001-public-evidence.md
docs/decisions/002-read-only-card-access.md
docs/decisions/003-session-identifiers.md
01-hardware/README.md
02-firmware-recovery/README.md
02-firmware-recovery/CASE-001.md
02-firmware-recovery/CASE-001.pt-BR.md
03-rfid-fundamentals/README.md
04-tag-inventory/README.md
05-lab-experiments/README.md
05-lab-experiments/LAB-002.md
05-lab-experiments/LAB-002.pt-BR.md
05-lab-experiments/LAB-003.md
05-lab-experiments/LAB-003.pt-BR.md
06-security-audits/README.md
07-automation/README.md
08-technical-reports/README.md
assets/README.md
scripts/check_public.py
scripts/publish.py
tests/test_public.py
tools/acl-analyzer/.gitignore
tools/acl-analyzer/LICENSE
tools/acl-analyzer/README.md
tools/acl-analyzer/README.pt-BR.md
tools/acl-analyzer/docs/CARD-READING.md
tools/acl-analyzer/docs/GUI-PLAN.md
tools/acl-analyzer/docs/GUI-VALIDATION.md
tools/acl-analyzer/docs/VALIDATION.md
tools/acl-analyzer/furia_acl/__init__.py
tools/acl-analyzer/furia_acl/__main__.py
tools/acl-analyzer/furia_acl/core.py
tools/acl-analyzer/furia_acl/gui.py
tools/acl-analyzer/furia_acl/reader.py
tools/acl-analyzer/furia_acl/session.py
tools/acl-analyzer/furia_acl/web/app.js
tools/acl-analyzer/furia_acl/web/icon.svg
tools/acl-analyzer/furia_acl/web/index.html
tools/acl-analyzer/furia_acl/web/style.css
tools/acl-analyzer/start-gui.cmd
tools/acl-analyzer/tests/browser_smoke.py
tools/acl-analyzer/tests/test_acl.py
tools/acl-analyzer/tests/test_gui.py
tools/acl-analyzer/tests/test_reader.py
tools/acl-analyzer/tests/test_session.py
""".strip().splitlines())

PATTERNS = {
    "local path": re.compile(r"(?i)[A-Z]:[\\/]Users[\\/]|/home/[A-Za-z0-9_.-]+/"),
    "GitHub token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"),
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    # Labelled identifier anywhere in a line, or an unlabelled run of separated hex bytes.
    # A compact unlabelled value cannot be told apart from a commit hash: review manually.
    "raw tag identifier": re.compile(
        r"(?i)\b(?:UID|CSN)s?\b[^\n]{0,40}?\b(?:0x)?(?:[0-9a-f]{2}[ :\-]?){3,9}[0-9a-f]{2}\b"
        r"|\b[0-9a-f]{2}([ :\-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){2,8}\b"),
    "email address": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
}

def scan_text(text):
    return [label for label, pattern in PATTERNS.items() if pattern.search(text)]

def validate(root):
    root = Path(root)
    errors = []
    found = set()
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if ".git" in rel.parts or "__pycache__" in rel.parts:
            continue
        name = rel.as_posix()
        if path.is_symlink():
            errors.append(f"Symlink not allowed: {name}")
            continue
        if path.is_dir():
            continue
        found.add(name)
        if name not in MANIFEST:
            errors.append(f"Unexpected file: {name}")
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            errors.append(f"Unreadable/non-text: {name}")
            continue
        # Report rule names only, never matching secret values.
        for label in scan_text(content):
            errors.append(f"{name}: possible {label}")
    errors.extend(f"Missing file: {name}" for name in sorted(MANIFEST - found))
    return sorted(errors)

if __name__ == "__main__":
    issues = validate(ROOT)
    if issues:
        print("\n".join(issues), file=sys.stderr)
        sys.exit(1)
    print(f"PASS: {len(MANIFEST)} manifest files; no common sensitive patterns found.")
