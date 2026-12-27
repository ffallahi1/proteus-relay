"""Generate one private PSF with the pinned official CPU model and verify it."""

import argparse
import errno
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

URL = "https://github.com/unblockable/upgen/releases/download/v0.1.0/upgen_example_greeting_string_model_v0.1.0.tar.gz"


def main():
    from relay.sidecar import validate
    from relay.store import write_private

    ap = argparse.ArgumentParser()
    ap.add_argument("output", type=Path)
    ap.add_argument("--seed", type=int)
    args = ap.parse_args()
    if args.output.exists():
        raise SystemExit("Choose a new output file")
    vendor = ROOT / "vendor" / "upgen"
    locked = ROOT / "protocol" / "generator.lock"
    manifest = ROOT / "protocol" / "generator.toml"
    tag = hashlib.sha256(locked.read_bytes() + manifest.read_bytes()).hexdigest()[:16]
    source = ROOT / "build" / ("upgen-" + tag)
    source.parent.mkdir(exist_ok=True)
    if not source.exists():
        with tempfile.TemporaryDirectory(dir=source.parent) as tmp:
            work = Path(tmp) / "upgen"
            shutil.copytree(
                vendor, work, ignore=shutil.ignore_patterns(".venv", "build", "__pycache__", ".git")
            )
            shutil.copyfile(locked, work / "uv.lock")
            shutil.copyfile(manifest, work / "pyproject.toml")
            try:
                work.rename(source)
            except OSError as exc:
                if exc.errno not in (errno.EEXIST, errno.ENOTEMPTY) or not source.is_dir():
                    raise
    cache = ROOT / "build" / "model"
    cache.mkdir(parents=True, exist_ok=True)
    archive = cache / "model.tar.gz"
    digest = json.loads((ROOT / "protocol" / "pins.json").read_text())["model_v0.1.0_sha256"]
    if not archive.exists():
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as f:
            candidate = Path(f.name)
        try:
            subprocess.run(
                [
                    "curl",
                    "--fail",
                    "--location",
                    "--silent",
                    "--show-error",
                    "--max-time",
                    "180",
                    "--output",
                    candidate,
                    URL,
                ],
                check=True,
            )
            if hashlib.sha256(candidate.read_bytes()).hexdigest() != digest:
                raise ValueError("Model checksum failed")
            os.replace(candidate, archive)
        finally:
            candidate.unlink(missing_ok=True)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError("Model checksum failed")
    subprocess.run(
        ["uv", "sync", "--locked", "--no-dev", "--python", "3.12"], cwd=source, check=True
    )
    program = (
        source
        / ".venv"
        / ("Scripts/upgen-generate.exe" if os.name == "nt" else "bin/upgen-generate")
    )
    with tempfile.TemporaryDirectory(dir=cache) as temp:
        tmp = Path(temp)
        names = ["best_params.pkl", "model/encoder.pkl", "model/model.torch"]
        with tarfile.open(archive) as tar:
            for name in names:
                member = tar.getmember(name)
                if not member.isfile() or member.size > 32 * 1024 * 1024:
                    raise ValueError("Invalid model member")
                (tmp / name).parent.mkdir(exist_ok=True)
                with tar.extractfile(member) as f:
                    (tmp / name).write_bytes(f.read())
        candidate = tmp / "candidate.psf"
        cmd = [
            program,
            source / "assets" / "config.json",
            *[tmp / n for n in names],
            "--output_filepath",
            candidate,
            "--log_level",
            "error",
        ]
        if args.seed is not None:
            cmd += ["--seed", str(args.seed)]
        subprocess.run(cmd, timeout=120, check=True, env=os.environ | {"OMP_NUM_THREADS": "1"})
        validate(candidate)
        write_private(args.output, candidate.read_bytes())
    print("Checked and saved", args.output)


if __name__ == "__main__":
    main()
