# Running the verification suite

Run commands from the extracted repository root. Use Python 3.12, uv, Git and the Rust compiler selected by the upstream toolchain file. The 0.1.1 Rust compiler was 1.97.0. Docker, a public server and a domain are unnecessary.

```sh
uv venv --python 3.12 .testenv
uv pip sync --python .testenv/bin/python --require-hashes dev.lock
python3 scripts/build_transport.py
.testenv/bin/python -m unittest discover -s tests -v
.testenv/bin/ruff check relay scripts tests
.testenv/bin/ruff format --check relay scripts tests
```

### Original and integrated Rust paths

In `vendor/proteus`, run `cargo build --release --locked` and `cargo test --locked`. Then return to the repository root and run:

```sh
.testenv/bin/python scripts/baseline.py vendor/proteus/target/release/proteus tests/fixtures/candidate-{701,702,703}.psf
.testenv/bin/python scripts/generate.py local-verification.psf --seed 702
.testenv/bin/python scripts/baseline.py bin/proteus local-verification.psf
```

The brace expansion above uses Bash. The genuine upstream checker transfers 65,536 bytes in each direction for every PSF. Each real standalone proxy pair then carries four simultaneous 65,536-byte random echo streams. The package retains three previously generated, public test-only fixtures. A newly generated file usually has a different digest even with the same seed.

### Desktop, dashboard and benchmark

```sh
xvfb-run -a .testenv/bin/python scripts/desktop_test.py
.testenv/bin/python scripts/build_desktop.py
xvfb-run -a .testenv/bin/python scripts/packaged_test.py
CHROMIUM=/path/to/chromium .testenv/bin/python scripts/dashboard_test.py
.testenv/bin/python scripts/benchmark.py
```

The two desktop tests require Tk-capable Python and an actual X display or Xvfb. The frozen desktop test additionally uses xdotool and curl. Port 1080 must be free in the temporary test environment. The dashboard runner uses a Chromium headless binary and the Playwright client. It authorizes only the ephemeral test server's public-key fingerprint for its isolated browser session. It creates a user, issues and decrypts a downloaded profile, and revokes the device through the rendered page.

The shipped standalone Linux client uses CPython 3.12.16 with Tk 8.6.13. The gateway and most tests used CPython 3.12.3. Run the frozen desktop test with the same Tk that built the executable, because it clicks at positions measured from its own window.

Tests exercise real processes and sockets for the transport, TLS, management API, SQLite and an isolated test origin. Focused tests use a controlled resolver result for mixed public/private answers and replace the desktop's file/password prompts to drive the UI. No test requires a third-party site. `evidence/` contains output from actual executions. Do not reuse the included tests' transport passwords on a real installation.

### Coverage and limits

* HTTP and nested HTTPS, exact binary downloads, six concurrent fetches and distinct stream payloads.
* Both half-close directions in an echo exchange, rejected credentials, malformed record length and unsupported address encodings.
* Device expiry and revocation, including an established connection, and fail-closed behavior when the database disappears.
* Local password negotiation, explicit rejection of passwordless clients in the default mode, remote target DNS, address policy and actual IPv6 loopback egress.
* Account quotas, server restart without client restart, manual client disconnect/reconnect and server certificate rejection.
* Administrative read/write roles, enrollment, duplicate and invalid input paths where implemented, node registration, configuration selection, backup and restore.
* Upstream system simulation requires Shadow, Tor and TGen and ran zero cases on this host. High-load endurance and real filtering networks remain unverified. On Windows the tests that need POSIX signals are skipped. The Windows package was tested separately (see [release status](RELEASE_STATUS.md)).

### Tooling

Run `pip-audit --no-deps --disable-pip -r requirements.lock` in the test environment. To audit an integrated Rust tree use the copy-and-apply instructions in the CI workflow before running `cargo audit`. Auditing the untouched vendored snapshot yields the original findings. The CPU-local Torch wheel and unpublished UPGen package cannot be matched by the PyPI-based scanner. The reviewed secret-scan baseline covers first-party runtime, adapter, scripts, deployment and CI; public test fixture passwords are intentional and excluded. Activate the test environment before running `python scripts/check_secrets.py`.

Strict Clippy still stops on one upstream `result_large_err` in generated ASN.1 reader code. `tests/test_regressions.py` covers F-01, F-02, F-03, F-07 and F-09 from 0.1.1, F-10, F-12, F-13, F-14 and F-15 from 0.1.2, and F-22 and F-23 from 0.1.3; `scripts/packaged_test.py` covers F-11. It takes about two minutes because it waits for real deadlines and moves several megabytes slowly for F-10; the F-10 case shrinks the host's TCP buffers and skips if it lacks the privilege to do so. A passing test or clean scanner output cannot establish production security or censorship resistance.
