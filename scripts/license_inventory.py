"""Collect Cargo license expressions and upstream notice files for the release."""

import argparse
import importlib.metadata as md
import json
import re
from pathlib import Path


def collect(cargo, root):
    out = root / "licenses"
    texts = out / "notices"
    texts.mkdir(exist_ok=True)
    listing = []
    missing = []

    def add(name, version, expression, files):
        paths = []
        for f in sorted(set(files)):
            if f.is_file():
                path = texts / (
                    re.sub(r"[^a-zA-Z0-9_.+-]", "_", f"{name}-{version}") + "_" + f.name
                )
                path.write_bytes(f.read_bytes())
                paths.append(path.relative_to(out).as_posix())
        listing.append(
            {
                "package": name,
                "version": version,
                "license": expression or "see upstream notice",
                "files": paths,
            }
        )
        if not paths:
            missing.append(name)

    for p in json.loads(cargo.read_text())["packages"]:
        directory = Path(p["manifest_path"]).parent
        files = [
            f
            for f in directory.iterdir()
            if f.name.lower().startswith(("license", "copying", "notice", "copyright"))
            and f.is_file()
        ]
        if p["name"] in {"enum-from", "proteus"}:
            files.append(root / "licenses" / "Proteus.txt")
        if p.get("license_file"):
            files.append(directory / p["license_file"])
        add(p["name"], p["version"], p.get("license"), files)
    # Only runtime and bundler packages, using the release build environment.
    packages = [
        ln.split("==")[0]
        for ln in (root / "requirements.lock").read_text().splitlines()
        if re.match(r"^[\w-]+==", ln)
    ]
    for name in [*packages, "pyinstaller", "pyinstaller-hooks-contrib"]:
        d = md.distribution(name)
        files = [
            d.locate_file(f)
            for f in d.files or []
            if f.name.lower().startswith(("license", "copying", "notice", "copyright"))
            and ("dist-info" in str(f) or len(f.parts) < 4)
        ]
        add(
            name,
            d.version,
            d.metadata.get("License-Expression") or (d.metadata.get("License") or "")[:160],
            files,
        )
    (out / "inventory.json").write_text(json.dumps(listing, indent=2) + "\n")
    (out / "missing-standalone-notices.json").write_text(json.dumps(missing, indent=2) + "\n")
    if any(not x["files"] and x["license"] == "see upstream notice" for x in listing):
        raise SystemExit("Dependency is missing both an identified license and a notice")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cargo_metadata", type=Path)
    a = p.parse_args()
    collect(a.cargo_metadata, Path(__file__).resolve().parents[1])
