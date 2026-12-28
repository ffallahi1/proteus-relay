"""Create a separate build tree, apply the reviewed integration, and atomically install."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
build = root / "build"
build.mkdir(exist_ok=True)
platform = os.environ.get("CARGO_BUILD_TARGET", "")  # set when building for another system
binary = "proteus.exe" if os.name == "nt" or "windows" in platform else "proteus"
target = build / "cargo-target"
with tempfile.TemporaryDirectory(dir=build) as tmp:
    source = Path(tmp) / "proteus"
    shutil.copytree(root / "vendor" / "proteus", source)
    subprocess.run(["git", "init", "--quiet"], cwd=source, check=True)
    for patch in ["dispatch.patch", "dependencies.patch", "bounded-read.patch"]:
        subprocess.run(
            ["git", "apply", "--whitespace=error", str(root / "protocol" / patch)],
            cwd=source,
            check=True,
        )
    shutil.copyfile(root / "protocol" / "fixed.rs", source / "src" / "cli" / "fixed.rs")
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "--target-dir", target], cwd=source, check=True
    )
    dest = root / "bin" / binary
    dest.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as f:
        staged = Path(f.name)
    try:
        shutil.copy2(target / platform / "release" / binary, staged)
        os.replace(staged, dest)
    finally:
        staged.unlink(missing_ok=True)
