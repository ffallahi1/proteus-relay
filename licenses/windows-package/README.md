# License texts for the Windows package

The archive `proteus-relay-windows-x64-0.1.4.zip` contains these parts. In the package, this folder is `licenses\windows-package`.

| Component | Version | License | Text |
|---|---|---|---|
| CPython and the parts inside it, such as Expat 2.9.0 and libmpdec 4.0.0 | 3.13.18 | Python license (PSF) and others | `python\LICENSE.txt` in the package, [cpython-3.13.18.txt](cpython-3.13.18.txt) |
| Runtime files of Microsoft | 14.44 | terms of Microsoft | `python\LICENSE.txt` in the package, section "Additional Conditions for this Windows binary build" |
| Tcl and Tk | 8.6.15 | TCL | `python\LICENSE.txt` in the package |
| Tix | 8.4.3 | BSD style and others | [tix-8.4.3.txt](tix-8.4.3.txt) |
| bzip2 | 1.0.8 | bzip2 (BSD style) | `python\LICENSE.txt` in the package |
| OpenSSL | 3.5.10 | Apache-2.0 | [openssl-3.5.10.txt](openssl-3.5.10.txt) |
| SQLite | 3.55.0 | Public domain | [sqlite-3.55.0.txt](sqlite-3.55.0.txt) |
| libffi | 3.8.3 | MIT | [libffi-3.8.3.txt](libffi-3.8.3.txt) |
| XZ Utils (`liblzma`) | 5.8.5 | 0BSD | [xz-5.8.5.txt](xz-5.8.5.txt), [xz-5.8.5_0BSD.txt](xz-5.8.5_0BSD.txt) |
| zlib | 1.3.1 | Zlib | [zlib-1.3.1.txt](zlib-1.3.1.txt) |
| cryptography, pycryptodomex, pyzipper, cffi, pycparser | see [inventory](../inventory.json) | see there | folders `*.dist-info` in `python\Lib\site-packages`, [`notices/`](../notices) |
| Proteus and its Rust packages (`proteus.exe`) | see [inventory](../inventory.json) | see there | [Proteus.txt](../Proteus.txt), [`notices/`](../notices), [Rust standard library](../Rust-standard-library.html) |
| libunwind of LLVM (`libunwind.dll`) | LLVM-MinGW 20261117 | Apache-2.0 with LLVM exceptions | [llvm-libunwind.txt](llvm-libunwind.txt) |
| Start code of MinGW-w64 in both `.exe` files | LLVM-MinGW 20261117 | ZPL-2.1, public domain and others | [mingw-w64-runtime.txt](mingw-w64-runtime.txt) |

The Python runtime is the official archive of [python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215). `scripts/build_windows.py` in the repository checks its SHA-256 and leaves out only pip and compiled caches.
