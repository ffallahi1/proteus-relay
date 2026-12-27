# Release verification • 0.1.2

**Functional research prototype — not validated for production use.** The verified runtime is Linux x86-64. The unsigned Windows x64 evaluation package has been run under Wine and not on Windows. No public service was deployed.

0.1.2 follows an independent verification of 0.1.1 in an isolated laboratory, including a full install on Ubuntu 24.04 under systemd. It carries ten corrections (F-10, F-12, F-13, F-14, F-15, F-17, F-18, F-19, F-20, and F-21 documentation) and documents one open limitation, F-16 (unauthenticated transport memory under a bandwidth flood). The [changelog](CHANGELOG.md) lists the corrections and the open issues; the independent report is `verification/FINAL_V011_VERIFICATION_AND_RELEASE_REPORT.md`. The tables below record the carried-over 0.1.1 verification; the rows updated for 0.1.2 are noted.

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

**How the packages were made.** The Linux transport was built with Rust 1.97.0 by `scripts/build_transport.py`. The Linux desktop executable was built by `scripts/build_desktop.py` with CPython 3.12.16 and Tk 8.6.13 from conda-forge, and needs glibc 2.35 or later. The Windows package is the 0.1.0 package with three Python modules and the documents replaced. Its launcher, runtime, libraries and `proteus.exe` are the 0.1.0 files. The transport corrections apply only to the server role, which the Windows client does not use.

## Component status

| Component | Implemented | Built | Tested | Known limitations |
|---|---|---|---|---|
| UPGen integration | Yes | Python package installed | Official generator, three independent specs and final locked generation workflow | Admin-side CPU model only; not all generated specs are guaranteed to pass. |
| Proteus integration | Yes | Original plus adapted Linux; adapted Windows cross-build | Original and adapted real network transfers, checker, Rust suites | No native Windows execution, independent cryptographic review or field testing. |
| Local proxy | Yes | Wheel and desktop | Linux SOCKS5 credentials, target names, binary transfers, parallel streams, actual packaged client | Loopback IPv4 listener; TCP CONNECT only. |
| Server proxy | Yes | Linux wheel and Rust adapter | HTTP, nested HTTPS, isolation, access policies, restart and open-stream revocation | Public policy allows TCP 80/443; one PSF per listener. |
| Control-plane API | Yes | Wheel | Authenticated HTTPS, read-only role, enrollment, inventory, revocation, settings, schema route | Single-node service. Remote node registry is inventory only. |
| Database | Yes | SQLite schemas and migration included | Migration, persistence, online backup, restored state, database outage | No PostgreSQL or replication. Recovery disables prior device tokens. |
| Windows client | Yes | Portable x64 bundle and launcher cross-built | Archive, wheel hashes, runtime digest and native binary headers checked. Run under Wine for 0.1.1 | Windows 11 execution, installer signing, credential storage and user workflow unverified. |
| Linux client | Yes | Standalone executable | Source GUI import/connect/reconnect/remove; frozen executable carried a real SOCKS5h HTTP transfer and disconnected | Tested on Ubuntu 24.04 x86-64; X11-compatible display. Other distributions and accessibility technologies unverified. |
| Admin dashboard | Yes | Bundled web assets | Real Chromium HTTPS login, user creation, encrypted download, profile verification and revocation | Single-node dashboard; administrator must deliver the file and unlock code securely. |
| Deployment | Partial | Directory installer, wheel, native binaries, systemd and Compose examples | Extracted Linux archive install, version checks, running local demo and transfer; 0.1.2 adds a full Ubuntu 24.04 systemd install verified independently (enable, start, stop, restart, crash recovery, reboot persistence, SIGTERM cleanup, memory limit, IPv6 egress) | Docker daemon still unverified. |
| Security testing | Partial | First-party tests and scan outputs | TLS identity check, bad tokens, expiry, revocation, policy, framing, local exposure, privileges and dependency scans | No independent audit or OS-wide bypass guarantee. Some generator packages outside scanner coverage. |
| Documentation | Yes | Markdown, OpenAPI JSON, file tree, manifest | Quick start exercised; local file references and archive integrity checked | Windows and system-service procedures identified as unverified. |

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

1. On a clean Windows 11 x64 machine, extract the portable ZIP, import a temporary device, connect, verify remote DNS with a controlled origin, transfer HTTP and HTTPS, disconnect, revoke an active device, and remove the profile. Record native file ACLs, inherited proxy settings and UI accessibility.
2. Exercise service installation, reboot, updates, backup and restoration on the intended Ubuntu/systemd or Docker platform. Validate outbound firewall restrictions and every management-network exception for that host.
3. Obtain independent review of the outer parser, TLS composition, profiles, local credentials, update and incident-response procedures. The operational relay still depends on experimental upstream software.
4. Evaluate realistic latency, packet loss, sustained concurrency and availability under load. Any field measurement needs appropriate authorization and must account for the paper's distribution assumptions.
5. Sign review artifacts, close redistribution/license obligations, establish a trusted update channel and test commercial operations before onboarding customers. No updater, payment system, anonymous-use guarantee or automatic cross-node provisioning is included.
