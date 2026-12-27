# License texts for the Linux desktop program

The single-file program `packages/ProteusRelay` in the archive `proteus-relay-0.1.3.zip` contains the native libraries and Python packages listed here. Their license texts are missing in that archive. They are collected in this folder and offered next to the archive as `proteus-relay-0.1.3-third-party-notices.zip`.

| Component | Version | License | Text | Source code |
|---|---|---|---|---|
| **GNU Readline** | 8.3 | **GPL-3.0** | [readline-8.3_GPL-3.0.txt](readline-8.3_GPL-3.0.txt) | [readline-8.3.tar.gz](https://ftp.gnu.org/gnu/readline/readline-8.3.tar.gz), SHA-256 `fe5383204467828cd495ee8d1d3c037a7eba1389c22bc6a041f627976f9061cc` |
| GCC runtime library (`libgcc_s`) | 14 (Ubuntu 24.04) | GPL-3.0 with GCC Runtime Library Exception 3.1 | [libgcc-14.txt](libgcc-14.txt) | [gcc.gnu.org](https://gcc.gnu.org/) |
| CPython | 3.12.16 | Python license (PSF) | [../Python-runtime.txt](../Python-runtime.txt) | [python.org](https://www.python.org/) |
| Tcl and Tk | 8.6.13 | TCL | [tcl-tk-8.6.13.txt](tcl-tk-8.6.13.txt) | [tcl-lang.org](https://www.tcl-lang.org/) |
| OpenSSL | 3.6.5 | Apache-2.0 | [openssl-3.6.5.txt](openssl-3.6.5.txt) | [openssl.org](https://www.openssl.org/) |
| SQLite | 3.55.0 | Public domain | [sqlite-3.55.0.txt](sqlite-3.55.0.txt) | [sqlite.org](https://www.sqlite.org/) |
| ncurses (`libtinfo`) | 6.6 | X11 and BSD-3-Clause | [ncurses-6.6.txt](ncurses-6.6.txt) | [invisible-island.net](https://invisible-island.net/ncurses/) |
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

The texts for the other parts of the program (cryptography, pycryptodomex, pyzipper, cffi, pycparser, typing-extensions, the PyInstaller start code and the Rust transport) are in the archive and in [`licenses/`](../).

How the list was made: the program was unpacked with PyInstaller's own archive reader. Seventeen of the eighteen native libraries were compared with the packages of [conda-forge](https://conda-forge.org/). Twelve are byte-identical, and five differ only in the folder name of the build computer. The eighteenth, `libgcc_s`, comes from the Ubuntu 24.04 system of the build computer; its package text is the one of Ubuntu's `libgcc-s1`.
