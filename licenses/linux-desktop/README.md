# License texts for the Linux desktop program

The single-file program `packages/ProteusRelay` in the archive `proteus-relay-0.1.4.zip` contains the native libraries and Python packages listed here.

| Component | Version | License | Text | Source code |
|---|---|---|---|---|
| GCC runtime library (`libgcc_s`) | 14 (Ubuntu 24.04) | GPL-3.0 with GCC Runtime Library Exception 3.1 | [libgcc-14.txt](libgcc-14.txt) | [gcc.gnu.org](https://gcc.gnu.org/) |
| CPython and the parts inside it, such as libmpdec | 3.12.16 | Python license (PSF) and others | [../Python-runtime.txt](../Python-runtime.txt), [cpython-3.12.16.txt](cpython-3.12.16.txt) | [python.org](https://www.python.org/) |
| Tcl and Tk | 8.6.13 | TCL | [tcl-tk-8.6.13.txt](tcl-tk-8.6.13.txt) | [tcl-lang.org](https://www.tcl-lang.org/) |
| OpenSSL | 3.5.10 | Apache-2.0 | [openssl-3.5.10.txt](openssl-3.5.10.txt) | [openssl.org](https://www.openssl.org/) |
| SQLite | 3.55.0 | Public domain | [sqlite-3.55.0.txt](sqlite-3.55.0.txt) | [sqlite.org](https://www.sqlite.org/) |
| libX11 | 1.8.14 | MIT and similar | [libX11-1.8.14.txt](libX11-1.8.14.txt) | [x.org](https://www.x.org/) |
| libxcb | 1.17.0 | MIT | [libxcb-1.17.0.txt](libxcb-1.17.0.txt) | [xcb.freedesktop.org](https://xcb.freedesktop.org/) |
| libXau | 1.0.12 | MIT | [libXau-1.0.12.txt](libXau-1.0.12.txt) | [x.org](https://www.x.org/) |
| libXdmcp | 1.1.5 | MIT | [libXdmcp-1.1.5.txt](libXdmcp-1.1.5.txt) | [x.org](https://www.x.org/) |
| Expat | 2.11.0 | MIT | [expat-2.11.0.txt](expat-2.11.0.txt) | [libexpat](https://github.com/libexpat/libexpat) |
| libffi | 3.7.0 | MIT | [libffi-3.7.0.txt](libffi-3.7.0.txt) | [libffi](https://github.com/libffi/libffi) |
| XZ Utils (`liblzma`) | 5.8.5 | 0BSD | [xz-5.8.5.txt](xz-5.8.5.txt), [xz-5.8.5_0BSD.txt](xz-5.8.5_0BSD.txt) | [tukaani.org](https://tukaani.org/xz/) |
| zlib | 1.3.2 | Zlib | [zlib-1.3.2.txt](zlib-1.3.2.txt) | [zlib](https://github.com/madler/zlib) |
| bzip2 | 1.0.8 | bzip2 (BSD style) | [bzip2-1.0.8.txt](bzip2-1.0.8.txt) | [bzip2](https://sourceware.org/bzip2/) |
| setuptools and the packages inside it | 84.2.1 | MIT; packaging: Apache-2.0 or BSD-2-Clause | `setuptools-*.txt` | [setuptools](https://github.com/pypa/setuptools) |
| packaging | 26.4 | Apache-2.0 or BSD-2-Clause | `packaging-26.4_*` | [packaging](https://github.com/pypa/packaging) |
| tomli | 2.5.0 | MIT | [tomli-2.5.0.txt](tomli-2.5.0.txt) | [tomli](https://github.com/hukkin/tomli) |

The texts for the other parts of the program (cryptography, pycryptodomex, pyzipper, cffi, pycparser, typing-extensions, the PyInstaller start code and the Rust transport) are in [`licenses/`](../).

How the list was made: the program was unpacked with PyInstaller's own archive reader. 15 of the 16 system libraries are byte-identical with the packages of [conda-forge](https://conda-forge.org/) that [`scripts/linux-desktop.lock`](../../scripts/linux-desktop.lock) names. The last one, `libgcc_s`, comes from the Ubuntu 24.04 system of the build computer; its package text is the one of Ubuntu's `libgcc-s1`.

The program of 0.1.3 also contained GNU Readline and ncurses. They were never used and are no longer included.
