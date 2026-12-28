"""Build the portable Windows package on Linux. How to use it: docs/DEVELOPMENT.md"""

import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# Official releases of github.com/mstorsjo/llvm-mingw and github.com/astral-sh/python-build-standalone
COMPILER = "e7a15a49a2ea95e9f3d8a9d0cfabe5052a4b10fb4777cc54de5a8c27b64bb701"  # 20261117
PYTHON = "8eeb270d51cc9cd544cb6c314719f170b251859b61016ec7915494d016ef5932"  # 3.13.18+20261215
PACKAGES = ("cffi", "cryptography", "pycparser", "pycryptodomex", "pyzipper")
MODULES = ("__init__", "client", "desktop", "network", "profile", "sidecar", "store")
DOCS = """
docs/WINDOWS.md docs/PROXY_BEHAVIOR.md docs/TROUBLESHOOTING.md docs/FAQ.md docs/CONFIGURATION.md
docs/SECURITY_AND_LIMITATIONS.md docs/VERIFICATION.md SECURITY.md CHANGELOG.md THIRD_PARTY_NOTICES.md
""".split()
# Build time of the starter in 0.1.0. With it, the same source gives the same file as in all releases.
STARTER_TIME = 1795641986


def unpack(archive, digest, target):
    with archive.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != digest:
            raise SystemExit(f"Wrong checksum: {archive.name}")
    with tarfile.open(archive) as tar:
        tar.extractall(target, filter="data")
    return next(target.iterdir())


def wheels(target, tmp):
    """Unpack the Windows files of the five packages that requirements.lock allows."""
    entries = re.split(r"(?m)^(?=[\w.-]+==)", (ROOT / "requirements.lock").read_text())[1:]
    wanted = [e for e in entries if e.split("==")[0] in PACKAGES]
    assert len(wanted) == len(PACKAGES)
    (tmp / "windows.lock").write_text("".join(wanted))
    cmd = [sys.executable, "-m", "pip", "download", "--quiet", "--no-deps", "--only-binary=:all:"]
    cmd += ["--platform", "win_amd64", "--python-version", "3.13", "--implementation", "cp"]
    cmd += ["--abi", "cp313", "--require-hashes", "-r", tmp / "windows.lock", "-d", tmp / "wheels"]
    subprocess.run(cmd, check=True)
    for wheel in sorted((tmp / "wheels").iterdir()):
        with zipfile.ZipFile(wheel) as z:
            assert not any(".data/" in name for name in z.namelist())
            z.extractall(target)


def document(source):
    """Copy a page. Links to files that are not in the package become plain text."""

    def link(m):
        path = (source.parent / m[2].split("#")[0]).resolve()
        known = path.name in {Path(p).name for p in DOCS} or not m[2].split("#")[0]
        return f"[{m[1]}]({Path(m[2]).name if m[2][0] != '#' else m[2]})" if known else m[1]

    text = re.sub(r"(?m)^!\[.*\n", "", source.read_text())
    return re.sub(r"\[([^\]]+)\]\((?!https?:)([^)\s]+)\)", link, text)


def main():
    from relay import VERSION

    ap = argparse.ArgumentParser()
    ap.add_argument("compiler", type=Path, help="llvm-mingw-...-ucrt-ubuntu-22.04-x86_64.tar.xz")
    ap.add_argument("python", type=Path, help="cpython-...-install_only_stripped.tar.gz")
    args = ap.parse_args()
    (ROOT / "build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as d:
        tmp = Path(d)
        mingw = unpack(args.compiler, COMPILER, tmp / "compiler")
        out = tmp / "ProteusRelay"
        out.mkdir()
        runtime = unpack(args.python, PYTHON, tmp / "python")
        skip = shutil.ignore_patterns("__pycache__", "Scripts", "pip", "pip-*.dist-info")
        shutil.copytree(runtime, out / "python", ignore=skip)
        packages = out / "python" / "Lib" / "site-packages"
        wheels(packages, tmp)
        (packages / "relay").mkdir()
        for name in MODULES:
            shutil.copyfile(ROOT / "relay" / f"{name}.py", packages / "relay" / f"{name}.py")

        cargo = os.environ.get("CARGO_HOME", Path.home() / ".cargo")
        rust = subprocess.check_output(["rustc", "--print", "sysroot"], text=True).strip()
        env = os.environ | {
            "PATH": f"{mingw / 'bin'}{os.pathsep}{os.environ['PATH']}",
            "CARGO_BUILD_TARGET": "x86_64-pc-windows-gnullvm",
            "CARGO_TARGET_X86_64_PC_WINDOWS_GNULLVM_LINKER": "x86_64-w64-mingw32-clang",
            # No folder names and no build time, so that everybody gets the same file.
            "RUSTFLAGS": f"--remap-path-prefix={cargo}=cargo --remap-path-prefix={rust}=rust "
            "-Clink-arg=-Wl,-Xlink=/timestamp:0",
        }
        subprocess.run([sys.executable, ROOT / "scripts/build_transport.py"], env=env, check=True)
        (out / "bin").mkdir()
        shutil.copyfile(ROOT / "bin" / "proteus.exe", out / "bin" / "proteus.exe")
        shutil.copyfile(
            mingw / "x86_64-w64-mingw32" / "bin" / "libunwind.dll", out / "bin" / "libunwind.dll"
        )
        windows = ROOT / "deployment" / "windows"
        cmd = ["x86_64-w64-mingw32-clang", "-O2", "-municode", "-mwindows", "-s"]
        cmd += [f"-Wl,-Xlink=/timestamp:{STARTER_TIME}", windows / "launcher.c"]
        subprocess.run([*cmd, "-o", out / "ProteusRelay.exe"], env=env, check=True)

        shutil.copyfile(windows / "start.pyw", out / "start.pyw")
        text = (windows / "README.txt").read_text().replace("VERSION", VERSION)
        (out / "README.txt").write_text(text, newline="\r\n")
        shutil.copyfile(ROOT / "LICENSE", out / "LICENSE.txt")
        (out / "docs").mkdir()
        for name in DOCS:
            (out / "docs" / Path(name).name).write_text(document(ROOT / name))
        shutil.copytree(
            ROOT / "licenses", out / "licenses", ignore=shutil.ignore_patterns("linux-desktop")
        )

        result = ROOT / "packages" / f"proteus-relay-windows-x64-{VERSION}.zip"
        result.parent.mkdir(exist_ok=True)
        stamp = time.gmtime(int(os.environ.get("SOURCE_DATE_EPOCH", time.time())))[:6]
        with zipfile.ZipFile(result, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            for path in sorted(p for p in out.rglob("*") if p.is_file()):
                info = zipfile.ZipInfo(path.relative_to(tmp).as_posix(), stamp)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (0o755 if path.suffix == ".exe" else 0o644) << 16
                z.writestr(info, path.read_bytes())
    print(result)


if __name__ == "__main__":
    main()
