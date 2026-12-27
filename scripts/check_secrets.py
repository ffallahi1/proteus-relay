"""Compare first-party source findings with the reviewed public-hash baseline."""

import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cmd = [
    "detect-secrets",
    "scan",
    "--all-files",
    "relay",
    "scripts",
    "deployment",
    "protocol",
    ".github",
]
found = json.loads(subprocess.check_output(cmd, cwd=root))["results"]
baseline = json.loads((root / "evidence" / "secret-scan.json").read_text())["results"]


def keys(d):
    return {(f, item["type"], item["hashed_secret"]) for f, items in d.items() for item in items}


new = keys(found) - keys(baseline)
if new:
    print("New possible secrets in", sorted({f for f, _, _ in new}), file=sys.stderr)
    raise SystemExit(1)
print("No unreviewed first-party secret scan findings.")
