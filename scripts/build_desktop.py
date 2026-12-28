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
    # libxcb.so.1 is loaded by the bundled libX11 at run time; PyInstaller's static scan misses it,
    # so the 0.1.1 build needed the system's copy and failed on a host without it (baseline F-20).
    for pattern in ("libtcl*.so", "libxcb.so.1"):
        for dep in sorted(set(lib.glob(pattern))):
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
        # The program does not use GNU Readline, and its license (GPL) would apply to the whole file.
        "--exclude-module",
        "readline",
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
