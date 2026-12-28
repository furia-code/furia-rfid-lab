"""Create a new public repository and open a reviewed foundation PR."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from check_public import ROOT, MANIFEST, validate

REPO = "furia-code/furia-rfid-lab"
BRANCH = "init/project-foundation"

def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, check=True, text=True)

def capture(*args):
    return subprocess.check_output(args, text=True).strip()

def main():
    issues = validate(ROOT)
    if issues:
        raise SystemExit("Public-content check failed:\n" + "\n".join(issues))
    for tool in ("git", "gh"):
        if not shutil.which(tool):
            raise SystemExit(f"Install {tool} before publication.")
    login = capture("gh", "api", "user", "--jq", ".login")
    if login.lower() != "furia-code":
        raise SystemExit("Wrong GitHub account; sign in as furia-code.")
    # Refuse to overwrite existing repos, even if empty.
    listed = capture("gh", "repo", "list", "furia-code", "--limit", "1000",
                     "--json", "name", "--jq", ".[].name")
    if "furia-rfid-lab" in listed.splitlines():
        raise SystemExit("Target exists. Inspect it manually; no overwrite attempted.")
    print(f"Target: https://github.com/{REPO} (PUBLIC)")
    print("Review these exact files before confirming:")
    print("\n".join(sorted(MANIFEST)))
    if input("Type PUBLISH to create the public repo and PR: ") != "PUBLISH":
        print("Cancelled. Nothing published.")
        return
    # An initial README-only commit permits a topic branch and PR.
    run("gh", "repo", "create", REPO, "--public", "--add-readme",
        "--description", "Authorized RFID/NFC hardware security research lab")
    try:
        with tempfile.TemporaryDirectory(prefix="furia-publish-") as tmp:
            checkout = Path(tmp) / "repo"
            run("gh", "repo", "clone", REPO, str(checkout))
            base = capture_branch(checkout)
            run("git", "switch", "-c", BRANCH, cwd=checkout)
            for name in sorted(MANIFEST):
                dest = checkout / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / name, dest)
            issues = validate(checkout)
            if issues:
                raise RuntimeError("Checkout validation failed: " + "; ".join(issues))
            run("git", "add", "--", *sorted(MANIFEST), cwd=checkout)
            run("git", "diff", "--cached", "--check", cwd=checkout)
            run("git", "diff", "--cached", "--stat", cwd=checkout)
            # Use GitHub's noreply address rather than exposing local Git identity.
            uid = capture("gh", "api", "user", "--jq", ".id")
            email = f"{uid}+{login}" + "@" + "users.noreply.github.com"
            run("git", "-c", f"user.name={login}", "-c", f"user.email={email}",
                "commit", "-m", "docs: establish FURIA RFID/NFC lab", cwd=checkout)
            run("git", "push", "-u", "origin", BRANCH, cwd=checkout)
            run("gh", "pr", "create", "--repo", REPO, "--base", base, "--head", BRANCH,
                "--title", "Establish FURIA RFID/NFC lab",
                "--body", "Bilingual docs, sanitized recovery case, roadmap and validation. "
                "Cold-start and tag-reading tests remain pending. Review before merge.",
                cwd=checkout)
    except Exception:
        print("Publication may be partial. Inspect the public repo and branch in GitHub "
              "before retrying; this script never overwrites an existing repository.",
              file=sys.stderr)
        raise
    print("PR created; review and merge manually on GitHub. No hardware changes.")

def capture_branch(checkout):
    return subprocess.check_output(
        ["git", "branch", "--show-current"], cwd=checkout, text=True).strip()

if __name__ == "__main__":
    main()
