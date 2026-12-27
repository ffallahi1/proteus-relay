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

The tests take about two minutes, because some of them wait for real time limits. They use real processes, sockets, TLS and SQLite on `127.0.0.1` and contact no other computer. With 0.1.3 there are 30 tests. A few are skipped where the system lacks something: IPv6, the right to shrink TCP buffers, or POSIX signals on Windows.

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

The release archive contains two older workflow files, `quality.yml` and `package.yml`. They were never run. One of them contained the clippy check that is known to stop. This file replaces them.

## Build the programs

| Program | Command | Result |
|---|---|---|
| Transport | `python scripts/build_transport.py` | `bin/proteus` |
| Python package | `uv build --wheel --out-dir packages` | `packages/proteus_relay_service-0.1.3-py3-none-any.whl` |
| Linux desktop program | `python scripts/build_desktop.py` | `packages/ProteusRelay` |

The desktop program contains the Python, Tk and system libraries of the computer it is built on. The released one was built with Python 3.12.16 and Tk 8.6.13 from conda-forge. Before you give such a program to others, collect the licenses of everything inside. The released one contains GNU Readline, which is under the GPL: [third-party notices](../THIRD_PARTY_NOTICES.md).

Building the same source twice does not give identical files.

### The Windows package

The package `proteus-relay-windows-x64-0.1.3.zip` **cannot be built completely from this repository**. It is the package of 0.1.0, in which the changed Python files and the documents were replaced:

| Part | Origin |
|---|---|
| `relay/*.py` | this repository, 0.1.3 |
| `proteus.exe` | built for 0.1.0 on Linux with LLVM-MinGW 20261117 and Rust 1.97.1. One patch used for it, `asn1-reader.patch`, is not in the repository. |
| `ProteusRelay.exe`, `start.pyw` | small starter, made for 0.1.0. The source code of the `.exe` is not in the repository. `start.pyw` can be read in the package. |
| `python/` | CPython 3.13.18 from [python-build-standalone](https://github.com/astral-sh/python-build-standalone) 20261124 and Windows packages from PyPI |

`scripts/build_transport.py` and `scripts/build_desktop.py` also have code for Windows. Nobody has run it there yet.

## Rules for changes

* **`vendor/` stays unmodified.** Changes to Proteus go into `protocol/` as a small patch, so that everybody can see them.
* **Old and new must work together.** Client and server from 0.1.0 on are compatible. A change of the messages between them needs a new number in `relay/__init__.py` (`WIRE`) and tests that the old version is refused properly.
* **The database moves forward only.** A new structure needs a new `user_version`, a migration in one transaction and a test with an old database.
* **No new destinations by accident.** Rules for addresses belong into one place, `Policy` in `relay/network.py`. The connection must use the address that was checked.
* **No secrets and no visited websites in logs.**
* **A correction comes with a test** that fails without it.
* **Test specifications are fixed.** `tests/fixtures/` must not change by a single byte. `.gitattributes` protects them from line-ending conversion.

## Make a release

1. Change the version in `relay/__init__.py`, `pyproject.toml`, `scripts/install.sh`, `deployment/Dockerfile` and `docs/openapi.json`.
2. Update the changelog, including known problems.
3. Build all programs, run all tests above, and test the finished archives from a fresh folder.
4. Create checksums, an annotated tag `vX.Y.Z` and a GitHub release with the archives, checksums and license texts.
5. Never replace the files of a published release. Publish a new version instead.
