# Portable Windows x64 build provenance

This guide records how the 0.1.0 Windows package was made. The launcher source, `scripts/windows_portable.py` and `protocol/asn1-reader.patch` that it names are not in this archive. Later versions are that package with the documents and changed first-party Python modules replaced: three modules in 0.1.1 and five in 0.1.2 and 0.1.3 (`__init__`, `client`, `desktop`, `network`, `sidecar`). The launcher, the Python runtime, the libraries and `proteus.exe` are the 0.1.0 files.

The Windows evaluation ZIP contains a GUI-subsystem launcher, the same first-party desktop Python modules as the Linux client, a bundled Python/Tk runtime, Windows wheels, and the fixed-peer Rust executable with its LLVM unwind DLL. Users can extract it and open ProteusRelay.exe. It requires a valid profile from a compatible server. No Python installation or terminal is needed for normal connections.

| Input | Pin |
|---|---|
| Compiler for cross-build | [LLVM-MinGW 20261117](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261117), llvm-mingw-20261117-ucrt-ubuntu-22.04-x86_64.tar.xz; SHA-256 e7a15a49a2ea95e9f3d8a9d0cfabe5052a4b10fb4777cc54de5a8c27b64bb701 |
| Rust | 1.97.1, target x86_64-pc-windows-gnullvm, same checked-in Rust patches and dependency lock as Linux |
| CPython | [Python Build Standalone release 20261124](https://github.com/astral-sh/python-build-standalone/releases/tag/20261124), cpython-3.13.18+20261124-x86_64-pc-windows-msvc-install_only_stripped.tar.gz; SHA-256 a455077dd29dd8637b3ab6d745fc0a210d3504a0dd6bd31195ce1e11a81ec9ae |
| Desktop wheels | pyzipper 0.4.0, pycryptodomex 3.24.2, cryptography 50.0.2, cffi 2.1.1 and pycparser 3.12. Each chosen binary's hash must match requirements.lock. |
| Client code | deployment/windows/launcher.c, deployment/windows/start.pyw and the seven first-party modules selected by scripts/windows_portable.py |

To repeat on a Linux build host, extract the verified LLVM-MinGW toolchain in a private build directory, set MINGW to its absolute root and add its bin directory to PATH. Obtain the verified CPython archive above. In the following commands start in the source root. The Rust build uses the library-provided parser and crypto implementation; the isolated patches apply before compilation.

```sh
root=$PWD
mkdir -p build/windows bin build/win-wheels
cp -r vendor/proteus build/windows/source
cd build/windows/source
git init -q
git apply "$root/protocol/dispatch.patch" "$root/protocol/dependencies.patch" "$root/protocol/asn1-reader.patch"
cp "$root/protocol/fixed.rs" src/cli/fixed.rs
rustup target add x86_64-pc-windows-gnullvm
PATH="$MINGW/bin:$PATH" CARGO_TARGET_X86_64_PC_WINDOWS_GNULLVM_LINKER=x86_64-w64-mingw32-clang \
    cargo build --release --locked --target x86_64-pc-windows-gnullvm
cp target/x86_64-pc-windows-gnullvm/release/proteus.exe "$root/bin/"
cp "$MINGW/x86_64-w64-mingw32/bin/libunwind.dll" "$root/bin/"
cd "$root"
python -m pip download --platform win_amd64 --python-version 3.13 --implementation cp --abi cp313 \
    --only-binary=:all: --no-deps -d build/win-wheels \
    pyzipper==0.4.0 pycryptodomex==3.24.2 cryptography==50.0.2 cffi==2.1.1 pycparser==3.12
python scripts/windows_portable.py /path/to/verified-cpython.tar.gz build/win-wheels \
    "$MINGW/bin/x86_64-w64-mingw32-clang" proteus-relay-windows-x64-0.1.0.zip
```

The package check verifies ZIP integrity, AMD64 PE headers, TLS and Tk components, input hashes and critical file presence. It does not execute Windows code. What was tested on Windows itself is in the [release status](RELEASE_STATUS.md). A separate native PyInstaller build recipe is in [client installation](CLIENT_INSTALLATION.md).
