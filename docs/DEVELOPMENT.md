# Development

How to build, test and change the project. For the way to propose a change see [contributing](../CONTRIBUTING.md). The parts of the code are described in [components](COMPONENTS.md).

## Set up

You need Linux, Git, [uv](https://docs.astral.sh/uv/getting-started/installation/), a C compiler and [rustup](https://rustup.rs/).

```sh
uv venv --python 3.12 .testenv
uv pip sync --python .testenv/bin/python --require-hashes dev.lock
. .testenv/bin/activate
python scripts/build_transport.py
```

`dev.lock` contains exact versions and hashes. The Rust version is fixed in `vendor/proteus/rust-toolchain.toml`.

## Tests

Run all commands in the main folder with the environment active.

```sh
python -m unittest discover -s tests
ruff format --check relay scripts tests
ruff check relay scripts tests
python scripts/check_secrets.py
```

The tests take about two minutes, because some of them wait for real time limits. They use real processes, sockets, TLS and SQLite on `127.0.0.1` and contact no other computer. With 0.1.4 there are 31 tests. A few are skipped where the system lacks something: IPv6, the right to shrink TCP buffers, or POSIX signals on Windows.

| File | Covers |
|---|---|
| `tests/test_service.py` | HTTP, HTTPS, parallel downloads, revocation, expiry, enrollment, restart, backup and restore, rules for addresses |
| `tests/test_limits.py` | Limits, malformed data, names with mixed addresses, database failure |
| `tests/test_regressions.py` | One test for each corrected finding that can be tested automatically |

More tests need additional programs:

| Command | Needs | Tests |
|---|---|---|
| `xvfb-run -a python scripts/desktop_test.py` | Tk, Xvfb | The desktop window with a real server |
| `xvfb-run -a python scripts/packaged_test.py` | the built `packages/ProteusRelay`, Xvfb, xdotool, curl; port 1080 free; the same Tk version and fonts that built the program, because the test measures where to click | The single-file program |
| `CHROMIUM=/path/to/chromium python scripts/dashboard_test.py` | Chromium | The dashboard in a real browser |
| `python scripts/baseline.py bin/proteus tests/fixtures/*.psf` | | The Proteus program alone |
| `python scripts/benchmark.py` | | Speed |
| `pip-audit --no-deps --disable-pip -r requirements.lock` | Internet | Known vulnerabilities in the Python packages |

### Rust tests

They run on a copy of Proteus with the changes of this project:

```sh
root=$PWD
copy=$(mktemp -d)
cp -r vendor/proteus "$copy/"
cd "$copy/proteus"
git init -q
git apply "$root"/protocol/dispatch.patch "$root"/protocol/dependencies.patch "$root"/protocol/bounded-read.patch
cp "$root/protocol/fixed.rs" src/cli/fixed.rs
cargo test --locked
cd "$root"
```

Expected: 104 and 11 tests pass. The third group, system tests with Shadow, TGen and Tor, runs zero tests unless these programs are installed.

`cargo clippy -- -D warnings` stops at one place in the original Proteus code ([known upstream](https://github.com/unblockable/proteus/issues/7)). `cargo audit` reports [one notice that does not apply](../SECURITY.md#notices-about-dependencies).

## Checks on GitHub

`.github/workflows/checks.yml` runs for every push to `main` and every pull request:

| Job | Does |
|---|---|
| Relay on Linux | builds the transport, checks the three test specifications, runs the Python tests, format, style, secret search, builds the Python package |
| Transport on Linux | applies the patches, checks the format of the adapter, runs the Rust tests |
| Links in the documents | `.github/scripts/check_docs.py`: every relative link, picture and heading exists |

A green mark means that these checks passed on Ubuntu 24.04, and nothing more. **Not checked there:** Windows, Docker, the desktop programs, the dashboard in a browser, the systemd service, the specification generator, vulnerabilities in dependencies.

The archives up to 0.1.3 contain two older workflow files, `quality.yml` and `package.yml`. They were never run. This file replaces them.

## Build the programs

| Program | Command | Result |
|---|---|---|
| Transport | `python scripts/build_transport.py` | `bin/proteus` |
| Python package | `uv build --wheel --out-dir packages` | `packages/proteus_relay_service-0.1.4-py3-none-any.whl` |
| Linux desktop program | see below | `packages/ProteusRelay` |
| Windows package | see below | `packages/proteus-relay-windows-x64-0.1.4.zip` |

`CARGO_BUILD_TARGET` tells `build_transport.py` to build for another system.

### The Linux desktop program

It contains the Python, Tk, OpenSSL and system libraries of the environment it is built in, and even the path of that environment. The program later looks there for configuration files. So the environment must be in a folder that ordinary users cannot create, and its versions must be supported.

`scripts/linux-desktop.lock` names every package of [conda-forge](https://conda-forge.org/) with its SHA-256. [micromamba](https://mamba.readthedocs.io/en/latest/installation/micromamba-installation.html) installs exactly these. Create the environment as root:

```sh
micromamba create --yes --prefix /opt/proteus-relay-build --file scripts/linux-desktop.lock
uv venv --python /opt/proteus-relay-build/bin/python .buildenv
uv pip sync --python .buildenv/bin/python --require-hashes dev.lock
.buildenv/bin/python scripts/build_desktop.py
```

`bin/proteus` must exist before. Building twice does not give identical files.

`python scripts/build_desktop.py` in another environment also works, with the versions of that environment. Before you give such a program to others, look inside and collect the licenses: [what the released one contains](../licenses/linux-desktop/README.md).

**Changing a version.** Update the lock file, build, and compare the version inside the finished program, not only the one in the environment. OpenSSL shows the [end of support](https://openssl-library.org/roadmap) for each series.

### The Windows package

It is built on Linux. `scripts/build_windows.py` accepts exactly two downloaded files and compares their SHA-256:

| File | From |
|---|---|
| `llvm-mingw-20261117-ucrt-ubuntu-22.04-x86_64.tar.xz` | [LLVM-MinGW](https://github.com/mstorsjo/llvm-mingw/releases/tag/20261117) |
| `cpython-3.13.18+20261215-x86_64-pc-windows-msvc-install_only_stripped.tar.gz` | [python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) |

```sh
rustup target add x86_64-pc-windows-gnullvm
python scripts/build_windows.py llvm-mingw-*.tar.xz cpython-*.tar.gz
```

| Part | Origin |
|---|---|
| `python/` | the official archive, without pip and compiled caches |
| `python/Lib/site-packages/` | five packages from PyPI, with the SHA-256 from `requirements.lock`, and `relay/*.py` |
| `bin/proteus.exe` | built by `build_transport.py` from the same source as the Linux program |
| `bin/libunwind.dll` | from LLVM-MinGW |
| `ProteusRelay.exe` | `deployment/windows/launcher.c`. The result is identical to the file in all earlier releases. |

The same input gives the same `proteus.exe`. For the released file, the Rust standard library for this target was compiled from the official source of Rust 1.97.1, because the build computer could not reach the download server of Rust. A build with the library from rustup therefore gives a different file.

`scripts/build_transport.py` and `scripts/build_desktop.py` also have code for running on Windows itself. Nobody has run it there yet.

## Rules for changes

* **`vendor/` stays unmodified.** Changes to Proteus go into `protocol/` as a small patch, so that everybody can see them.
* **Old and new must work together.** Client and server from 0.1.0 on are compatible. A change of the messages between them needs a new number in `relay/__init__.py` (`WIRE`) and tests that the old version is refused properly.
* **The database moves forward only.** A new structure needs a new `user_version`, a migration in one transaction and a test with an old database.
* **No new destinations by accident.** Rules for addresses belong into one place, `Policy` in `relay/network.py`. The connection must use the address that was checked.
* **No secrets and no visited websites in logs.**
* **A correction comes with a test** that fails without it.
* **Test specifications are fixed.** `tests/fixtures/` must not change by a single byte. `.gitattributes` protects them from line-ending conversion.

## Make a release

1. Look for known vulnerabilities and ended support: Python and Rust packages, `scripts/linux-desktop.lock`, the two files for `build_windows.py`, the Docker image.
2. Change the version in `relay/__init__.py`, `pyproject.toml`, `scripts/install.sh`, `deployment/Dockerfile` and `docs/openapi.json`.
3. Update the changelog, including known problems.
4. Build all programs, look at the list of files inside, run all tests above, and test the finished archives from a fresh folder.
5. Create checksums, then a GitHub release with the archives and the checksums. Its tag `vX.Y.Z` belongs on the commit that the archives were built from.
6. Never replace the files of a published release. Publish a new version instead.
