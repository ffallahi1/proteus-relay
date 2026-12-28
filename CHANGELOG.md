# Changelog

All releases of Proteus Relay, newest first. Findings have fixed numbers (F-01, F-02, …) that are used in all documents. Corrections of earlier statements stay visible here.

## 0.1.4 (28 December 2026)

A security release after a review of all dependencies, built programs and the project's own code. It contains no new functions. The wire version, database schema, profile format and configuration are unchanged; clients and servers from 0.1.0 to 0.1.4 work together. The numbers with SA come from this review.

| ID | Severity | Corrected | Where |
|---|---|---|---|
| SA-02 | Medium | The Linux desktop program contained OpenSSL 3.6.5. The support for that series ended on 1 November 2026. It now contains 3.5.10 from the series with long-term support. | `packages/ProteusRelay`, `scripts/linux-desktop.lock` |
| SA-01 | Low | `filelock` 4.2.1 in the specification generator had 30 known vulnerabilities. Replaced by 4.3.0, the first version that corrects all of them. The generator makes the same specifications as before. | `protocol/generator.toml`, `protocol/generator.lock` |
| SA-03 | Low | The Windows package contained OpenSSL 3.5.9. It now uses a newer build of the same Python version with OpenSSL 3.5.10, SQLite 3.55.0 and other newer libraries. | Windows package |
| SA-04 | Low | `cryptography` 50.0.2 contained OpenSSL 4.0.3 with 19 known vulnerabilities. Replaced by 51.0.1 with OpenSSL 4.1.1. | `requirements.lock`, `dev.lock` |
| SA-05 | Low | The Linux desktop program looked for the configuration of OpenSSL in a folder of the build computer below `/home`. Another user of the same computer who could create this folder could have run own code in the program. The folder is now below `/opt`, where only root can create it. | `packages/ProteusRelay` |
| SA-06 | Low | The Docker image used Python 3.12.14. Twelve corrections of Python were missing. | `deployment/Dockerfile` |
| SA-07 | Low | `proteus.exe` was still the file of 0.1.0 and did not have a later correction (F-09). It is now built from the current source. | Windows package |
| F-04 | Low | The starter of the Windows package had no source code, and nobody could build the package. Both are in the repository now. The starter compiles to exactly the file of the earlier releases. | `deployment/windows/`, `scripts/build_windows.py` |
| F-05 | Low | The server accepted a specification that sends the user data without the outer encryption. The command `stage` now refuses it. Specifications that are already loaded keep working. | `relay/cli.py`, `relay/sidecar.py` |

**License.** The project's own code is now available under the [BSD 3-Clause License](LICENSE). Both archives contain the license texts of all parts. The Linux desktop program no longer contains GNU Readline and ncurses, which it never used.

**Documents.** The README now begins with an explanation in simple words. It names the purpose of the project, censorship circumvention and anonymity at both ends, and says that neither is guaranteed.

**Corrected statements.**

* The documents said that the reports about `filelock` appeared after the release of 0.1.3. In fact they were published on 4 December 2026, three weeks before it. The last search for known vulnerabilities had been in November.
* They also said that the corrections missing in `proteus.exe` concern the server role only. For F-09 that was wrong, because client and server share this code.

### Known issues

* **F-16 is still open.** Do not run the server on a public address. See the [security policy](SECURITY.md#known-limitations), which also lists the other open points.
* **Unclear messages of the command-line client.** It ends without a message if the server cannot be reached, and with a long Python error if the device is revoked or expired.

### Upgrading

Replace the application, or install the server in a new directory and start 0.1.4 with the same state directory, after a backup. Saved profiles stay where they are.

If you want to scan the files yourself: some notices remain and do not apply. They are explained in the [security policy](SECURITY.md#notices-about-dependencies).

## 0.1.3 (25 December 2026)

A small correction release for 0.1.2. It corrects two mistakes that 0.1.2 introduced, completes its correction F-15 and takes back statements in its documents that were wrong. The wire version, database schema, profile format and configuration are unchanged; clients and servers from 0.1.0 to 0.1.3 work together.

| ID | Severity | Corrected | Where |
|---|---|---|---|
| F-22 | Medium | **Introduced by 0.1.2.** A server or client started with `nohup` ended when its terminal closed; in 0.1.1 it kept running. 0.1.2 handled SIGHUP even when the program had been started with that signal ignored, which is what `nohup` does. The signal now stays ignored in that case. Without `nohup`, closing the terminal still ends the program and removes the temporary specification (F-13, F-15). | `relay/cli.py`, `relay/desktop.py` |
| F-23 | Low | The client kept the decrypted specification in the user's temporary folder for the whole session. It stayed there when the program ended without its normal cleanup: at a sign-out of Windows (found with a simulated sign-out), at the end of a Linux graphical session, or when the process was killed. F-15 in 0.1.2 covered only the signals SIGTERM and SIGHUP. The file is now deleted as soon as the transport has read it, a moment after Connect. | `relay/client.py` |
| F-24 | Medium | Wrong statements in the 0.1.2 documents. They said that a limit on simultaneous connections per source protects against F-16, and that a test had shown it. The limit was tested only against the connection floods of F-01. They also called the verification independent; it was done by the party that made the corrections. Several statements about Windows were outdated. | Documents |
| F-25 | Low | **Introduced by 0.1.2.** Its new tests imported modules that exist only on Linux, so the test step of the Windows build could not start. Tests that need POSIX signals are now skipped on Windows. | `tests/test_regressions.py` |

The Windows package of 0.1.2 was run on Windows itself for the first time: Windows 11 Home x64 (26H2, build 26300), with a standard user account, 125 % display scaling, Defender and Smart App Control switched on. All 37 checks passed; the [release status](docs/VERIFICATION.md) lists what they covered. The same run confirmed F-10, F-12 and F-17 on Windows with the 0.1.1 client and their correction with 0.1.2.

`tests/test_regressions.py` adds tests for F-22 and F-23; both fail on 0.1.2.

### Known issues

* **F-16: memory use by peers that have not been admitted.** There is still no upper limit on what the transport accepts before a peer is admitted. A sender with enough bandwidth can drive the transport's memory to the service's limit; systemd then restarts it within seconds. A correct fix needs a bound inside the transport that does not break large legitimate uploads. **No tested protection exists.** Fewer connections per source reduce the exposure at most. Keep a public listener reachable only from the networks that need it.
* **A sustained flood of connections can still fill the 64 slots.** Service returns within about 10 seconds of the last idle connection, or about 40 seconds if the peers hold the specification. A limit on simultaneous connections per source in a firewall protected the service in the laboratory; a limit on the connection rate alone did not.
* **Finished sessions can stay open for up to 30 seconds** (side effect of the F-10 correction in 0.1.2). While the end of a transfer is still being delivered, the connection stays open and is no longer counted in the limit of eight sessions per user. Normal clients close at once. In a test, one authorised device that neither read nor closed kept 30 finished connections open for 30 seconds; with 0.1.1 they ended after about one second. The limit of 120 new sessions per device and minute still applies.
* **F-10, remaining limit.** A finished transfer has 30 seconds to deliver its last part. A receiver that is too slow for that still loses it, without an error. In the laboratory, with socket buffers of 256 KiB, a half-closed download of 5 MiB arrived complete at 25 KiB/s and faster; at 18 KiB/s the last 263 KB were missing and at 12 KiB/s the last 912 KB.
* **F-05, specifications without encryption.** The checker accepts a hand-made specification that has no crypto section. UPGen does not produce these. The inner TLS session still protects the content; an observer sees only that TLS is in use and the fixed name `relay.internal`.
* **Windows.** The program is not signed, so Windows may warn about it or block it, above all when the ZIP was downloaded with a browser; this was not tested. Through the application window a transfer reached 1.1 MiB/s on the test computer, because the window drives the network in 20 ms steps; the same client without the window reached about 24 MiB/s. On displays with scaling above 100 % the text looks slightly soft.

### Upgrading

Replace the application, or install the server in a new directory, back up the state directory and start 0.1.3 with the same state directory. Saved profiles stay where they are. The server needs the update if you start it with `nohup`. All clients benefit from F-23.

## 0.1.2 (25 December 2026)

A correction release after a second verification of 0.1.1 in an isolated laboratory, including a full deployment on Ubuntu 24.04 under systemd. *(0.1.3 corrected this entry: the sentences on protection against F-16 and the word "independent" were wrong.)* The wire version, database schema, profile format and configuration are unchanged; 0.1.0, 0.1.1 and 0.1.2 clients and servers work together, and existing profiles and state directories keep working. The verification confirmed the 0.1.1 corrections and found the items below. Ten are corrected here, among them the wrong or outdated statements in the documents of 0.1.1 (F-21); one (F-16) is documented as an open limitation.

| ID | Severity | Corrected | Where |
|---|---|---|---|
| F-10 | Medium | A half-closed transfer read slowly by the far end lost its last part — up to about 1 MB — with no error, because the TLS connection was closed one second after the data was sent. A completed session is now given time to flush before the TLS layer is aborted. | `relay/network.py`, `relay/client.py` |
| F-12 | Medium | Disconnect never finished if a local application had stopped reading a download; the completion of F-02 for that case. Disconnect now ends such streams at once. | `relay/client.py` |
| F-16 | Medium | **Open, documented, not corrected here.** An unauthenticated peer with enough bandwidth could still make the transport use memory in proportion to what it sends, enough to reach the service's memory limit. See the known issues. | — |
| F-13 | Low | Closing the server's terminal or SSH session (SIGHUP) left the running specification in the state directory, like F-07's SIGTERM. SIGHUP is now handled the same way. | `relay/cli.py` |
| F-14 | Low | The management API answered 500 instead of 404 for a user or device identifier past 64 bits. | `relay/management.py` |
| F-15 | Low | Stopping the client with SIGTERM or SIGHUP (a logout or shutdown) left the decrypted specification on disk; the client counterpart of F-07. | `relay/cli.py`, `relay/desktop.py` |
| F-17 | Low | On Windows, connecting opened a stray console window over the application. The transport is now started without a console. | `relay/sidecar.py` |
| F-18 | Low | The installed `proteus-relay` command and `./run` printed a Python traceback for ordinary mistakes (a port in use, a duplicate name, a wrong unlock code) instead of the short message. | `pyproject.toml`, `relay/cli.py` |
| F-19 | Low | A non-numeric local port in the desktop application showed Python's internal message instead of guidance. | `relay/desktop.py` |
| F-20 | Low | The 0.1.1 Linux desktop file did not start on a system without the shared `libxcb` library; a regression from the 0.1.1 rebuild. The library is now bundled. | `scripts/build_desktop.py` |

`tests/test_regressions.py` adds tests for F-10, F-12, F-13, F-14 and F-15. F-17, F-19 and F-20 are covered by the manual and packaged-application tests.

### Known issues

* **F-16: memory use by peers that have not been admitted.** F-09 made memory follow the bytes received rather than an announced length, but there is still no upper limit before a peer is admitted. A sender with enough bandwidth can drive the transport's memory to the service's limit; systemd then restarts it within seconds. A correct fix needs a bound inside the transport that does not break large legitimate uploads, which is left to a later release. No tested protection exists.
* **A sustained flood can still fill the 64 slots.** Service returns within about 10 seconds of the last idle connection, or about 40 seconds if the peers hold the specification. In the laboratory a limit on simultaneous connections per source in a firewall protected the service; a limit on the connection *rate* did not, because a peer that holds the specification keeps each connection for up to 40 seconds.
* **F-05, specifications without encryption.** The checker accepts a hand-made specification that has no crypto section. UPGen does not produce these. The inner TLS session still protects the content; an observer sees only that TLS is in use and the fixed name `relay.internal`.
* The Windows package had been run under Wine and not on Windows itself when 0.1.2 was released.

### Upgrading

Server: install 0.1.2 in a new directory, back up the state directory, then start 0.1.2 with the same state directory. The server benefits most, from F-10 and F-13. Clients: replace the application. Saved profiles stay where they are.

## 0.1.1 (25 December 2026)

A correction release. The wire version, database schema, profile format and configuration are unchanged. 0.1.0 and 0.1.1 clients and servers work together, and existing profiles and state directories keep working. The server needs the update most: the two transport corrections protect its public port.

| ID | Severity | Corrected | Where |
|---|---|---|---|
| F-01 | High | 64 unauthenticated TCP connections could take every transport slot for up to an hour. A peer that leaves, or that does not reach the gateway within 10 seconds, now loses its slot. So does one that keeps its connection for 30 seconds after the gateway has closed the session. | `protocol/fixed.rs` |
| F-09 | High | One unauthenticated connection could announce a 4 GiB record and make the server allocate it. Memory now grows only with bytes received. Found while testing F-01. | `protocol/bounded-read.patch` |
| F-11 | High | The Linux desktop executable in the 0.1.0 source archive could not start TLS, so unlocking any profile failed with "Profile is damaged, incompatible, or the unlock code is incorrect". It is rebuilt on a different Python runtime. | `packages/ProteusRelay` |
| F-02 | Medium | Disconnect waited for open streams to end by themselves. It now closes them at once. | `relay/client.py` |
| F-03 | Medium | The desktop's keepalive counted towards the limit of 120 admissions per minute, so a busy client could be disconnected. Only CONNECT requests count now. | `relay/network.py` |
| F-07 | Low | Stopping the service with SIGTERM, as systemd does, left the running specification in a temporary directory. | `relay/cli.py` |

`tests/test_regressions.py` covers F-01, F-02, F-03, F-07 and F-09 (and F-10, F-12, F-13, F-14, F-15 as of 0.1.2). `scripts/packaged_test.py` covers F-11.

### Known issues

* **A sustained flood can still fill the 64 slots.** Service returns within about 10 seconds of the last idle connection, or about 40 seconds if the peers hold the PSF. An attacker who keeps reconnecting can keep the slots busy. Limit connection rates per source in front of a public listener.
* **F-10, slow half-closed downloads.** If an application closes its sending side early and then reads slowly, the last part of the download, up to about 512 KB, is occasionally lost without an error. In tests this affected about 3 streams in 90, in 0.1.0 and 0.1.1 alike. Browsers and curl do not normally half-close.
* **F-05, specifications without encryption.** The checker accepts a hand-made PSF that has no crypto section. UPGen does not produce these. The inner TLS session still protects the content.
* The Windows package has been run under Wine and not on Windows itself.

### Upgrading

Server: install 0.1.1 in a new directory, back up the state directory, then start 0.1.1 with the same state directory. Clients: replace the application. Saved profiles stay where they are.

## 0.1.0 (25 November 2026)

First release.
