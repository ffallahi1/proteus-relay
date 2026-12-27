"""Build on the target OS using its Python/Tk and compiled sidecar."""

import os
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
binary = root / "bin" / ("proteus.exe" if os.name == "nt" else "proteus")
extra = []
if sys.platform == "linux":
    lib = Path(sys.base_prefix) / "lib"
    for dep in sorted(set(lib.glob("libtcl*.so"))):
        extra.extend(["--add-binary", f"{dep}:."])
subprocess.run(
    [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onefile",
        "--windowed",
        "--name",
        "ProteusRelay",
        "--paths",
        str(root),
        *extra,
        "--add-binary",
        f"{binary}:bin",
        "--workpath",
        str(root / "build" / "pyinstaller"),
        "--distpath",
        str(root / "packages"),
        "--specpath",
        str(root / "build"),
        str(root / "scripts" / "desktop_entry.py"),
    ],
    cwd=root,
    check=True,
)
