# Release verification • 0.1.3

**Functional research prototype — not validated for production use.** The verified server runtime is Linux x86-64. The client was tested on Linux x86-64 and, as the unsigned portable package, on Windows 11 x64. No public service was deployed. All verification was done by the party that made the corrections; there has been no independent audit.

0.1.3 corrects F-22 and F-25 (mistakes introduced by 0.1.2), F-23 (the decrypted specification stayed on disk when the client ended without cleanup) and F-24 (wrong statements in the documents of 0.1.2). One defect stays open: F-16, memory use by peers that have not been admitted. The [changelog](CHANGELOG.md) lists corrections and known issues. The complete results are in the verification archive that is delivered with the release.

## Tested on Windows 11

The package of 0.1.2 was run on a real computer on 25 December 2026: Windows 11 Home x64 (26H2, build 26300), with a standard user account, 125 % display scaling, Defender and Smart App Control switched on. The test server ran on the same computer. 37 checks passed and none failed.

| Area | Covered |
|---|---|
| Start and profile | Start through the Windows shell, native file dialog, wrong unlock code, import, removal |
| Connection | HTTP, HTTPS, names resolved at the server, Windows' own `curl.exe`, password required, loopback sockets only, no UDP |
| Transfers | 64 MiB down, 16 MiB up, eight downloads at once, slow half-closed transfers in both directions, each of three specifications |
| End of a session | Disconnect, Disconnect during a paused download, device revoked, server gone, window closed, program killed |
| Use | Keyboard only, restart with a saved profile, port in use, wrong port |
| Files | Access lists of the profile folder and the temporary specification; package folder unchanged after use |

Not covered: a ZIP downloaded with a browser, a real sign-out, sleep and network changes, screen readers, Windows 10, Arm, and a server on another computer. 0.1.3 changes three Python modules of the package: `__init__.py`, `client.py` and `desktop.py`.

## Checked again for 0.1.1

| Area | Result |
|---|---|
| Python service tests | 22 passed and 1 skipped (the host has no IPv6). Six are new regression tests. Against 0.1.0, the five that cover a defect fail. |
| Rust transport tests | 104 unit and 11 fixture tests passed, including one new test. |
| Connection floods | Six kinds of flood against each of three specifications. Service returned in all 18 cases: in 11 seconds or less without the PSF and in 36 seconds with it. |
| Memory | 64 connections sending random bytes: at most 13 MiB resident. One such connection used 3.6 GiB in 0.1.0. |
| Legitimate traffic | 24 MiB downloads, an 80-second slow download, a 75-second quiet session and 20 echo streams against each specification. One slow half-closed download lost its last 35 KB, which is the known issue F-10. |
| Mixed versions | A 0.1.0 client with a 0.1.1 server and the reverse, with each specification. |
| Linux desktop | The rebuilt executable unlocked a profile, connected, carried an HTTP request and closed an open stream on Disconnect. |
| Dashboard | Sign-in, enrollment, download and revocation in Chromium. |
| Windows package | Under Wine 9: the application window opened. The bundled Python and `proteus.exe` connected to a Linux 0.1.1 server, transferred data and closed an open stream on Disconnect. |
| Not repeated | The RustSec audit, the generator audit, generation of a new specification, installation on systemd or Docker, and the 140-second idle test. Dependency versions are unchanged. |

**How the packages were made.** The Linux transport was built with Rust 1.97.0 by `scripts/build_transport.py`. The Linux desktop executable was built by `scripts/build_desktop.py` with CPython 3.12.16 and Tk 8.6.13 from conda-forge, and needs glibc 2.35 or later. The Windows package of 0.1.1 is the 0.1.0 package with three Python modules and the documents replaced. Its launcher, runtime, libraries and `proteus.exe` are the 0.1.0 files. The transport corrections apply only to the server role, which the Windows client does not use.

## Component status

| Component | Implemented | Built | Tested | Known limitations |
|---|---|---|---|---|
| UPGen integration | Yes | Python package installed | Official generator, three independent specs and final locked generation workflow | Admin-side CPU model only; not all generated specs are guaranteed to pass. |
| Proteus integration | Yes | Original plus adapted Linux; adapted Windows cross-build | Original and adapted real network transfers, checker, Rust suites | No independent cryptographic review or field testing. On Windows only the package described above was run. |
| Local proxy | Yes | Wheel and desktop | Linux SOCKS5 credentials, target names, binary transfers, parallel streams, actual packaged client | Loopback IPv4 listener; TCP CONNECT only. |
| Server proxy | Yes | Linux wheel and Rust adapter | HTTP, nested HTTPS, isolation, access policies, restart and open-stream revocation | Public policy allows TCP 80/443; one PSF per listener. |
| Control-plane API | Yes | Wheel | Authenticated HTTPS, read-only role, enrollment, inventory, revocation, settings, schema route | Single-node service. Remote node registry is inventory only. |
| Database | Yes | SQLite schemas and migration included | Migration, persistence, online backup, restored state, database outage | No PostgreSQL or replication. Recovery disables prior device tokens. |
| Windows client | Yes | Portable x64 bundle and launcher cross-built | Run on Windows 11 with 0.1.2, see above | Not signed. About 1 MiB/s through the window. |
| Linux client | Yes | Standalone executable | Source GUI import/connect/reconnect/remove; frozen executable carried a real SOCKS5h HTTP transfer and disconnected | Tested on Ubuntu 24.04 x86-64; X11-compatible display. Other distributions and accessibility technologies unverified. |
| Admin dashboard | Yes | Bundled web assets | Real Chromium HTTPS login, user creation, encrypted download, profile verification and revocation | Single-node dashboard; administrator must deliver the file and unlock code securely. |
| Deployment | Partial | Directory installer, wheel, native binaries, systemd and Compose examples | Extracted Linux archive install, version checks, running local demo and transfer; 0.1.2 adds a full Ubuntu 24.04 systemd install (enable, start, stop, restart, crash recovery, reboot persistence, SIGTERM cleanup, memory limit, IPv6 egress) | Docker daemon still unverified. |
| Security testing | Partial | First-party tests and scan outputs | TLS identity check, bad tokens, expiry, revocation, policy, framing, local exposure, privileges and dependency scans | No independent audit or OS-wide bypass guarantee. Some generator packages outside scanner coverage. |
| Documentation | Yes | Markdown, OpenAPI JSON, file tree, manifest | Quick start exercised; local file references and archive integrity checked | The Windows build recipe and the Docker procedure have not been run. |

## Evidence from 0.1.0

These entries describe the 0.1.0 runs. Results for 0.1.1 are in `evidence/0.1.1/` in the source archive. Some files named below were never part of the 0.1.0 source archive.

* `evidence/upstream-baseline.txt` and `integrated-baseline.txt`: each of three different generated specifications passed a 65,536-byte checker run and four concurrent random TCP echo transfers.
* `evidence/upstream-tests.txt`: 103 Rust unit tests and 11 Rust fixture integrations passed. `sidecar-tests-final.txt`: 104 unit tests and 11 fixture integrations passed. The sets overlap. The adapted build adds a DER known-byte test. Shadow, TGen and Tor system tests ran zero cases.
* `evidence/service-tests-final.txt`: 17 Python test cases passed. The real-clock test separately maintained an active echo session for 140 seconds and observed the idle connection close after about 120 seconds.
* `evidence/desktop-test.txt`, `packaged-e2e.txt`, `dashboard-test.txt` and `archive-install-test.txt` cover distinct application entry points. A packaging-only TLS initialization failure exposed by the frozen-client test was corrected using the Debian CPython 3.13 build. The corrected executable transferred the expected application bytes.
* `evidence/windows-cross-build.txt`, `windows-imports.txt` and `windows-package.txt` record cross-compilation and structural checks. No native Windows execution was counted as a pass.
* `evidence/benchmark.json` records the seven direct and seven proxied measured downloads and the additional resource/restart samples. See [performance](PERFORMANCE.md).
* `evidence/clippy.txt`, `python-lint.txt`, `rust-audit-final.json`, `python-audit.json`, `generator-audit-final.json` and the secret scan record checks scoped to the actual dependency sets. The generator scanner skipped two entries. Review [security findings](SECURITY_REVIEW.md).

## Remaining release gates

1. On Windows, start a package that was downloaded with a browser and note what Windows says about the unsigned program. Test a real sign-out, sleep, a change of network, a screen reader and a server on another computer.
2. Exercise service installation, reboot, updates, backup and restoration on the intended platform; so far this was done on Ubuntu 24.04 with systemd in a virtual machine, and not with Docker. Validate outbound firewall restrictions and every management-network exception for that host.
3. Obtain independent review of the outer parser, TLS composition, profiles, local credentials, update and incident-response procedures. The operational relay still depends on experimental upstream software.
4. Evaluate realistic latency, packet loss, sustained concurrency and availability under load. Any field measurement needs appropriate authorization and must account for the paper's distribution assumptions.
5. Sign review artifacts, close redistribution/license obligations, establish a trusted update channel and test commercial operations before onboarding customers. No updater, payment system, anonymous-use guarantee or automatic cross-node provisioning is included.
