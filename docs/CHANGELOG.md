# Changelog

## 0.1.2 (25 December 2026)

A correction release after an independent verification of 0.1.1 in an isolated laboratory, including a full deployment on Ubuntu 24.04 under systemd. The wire version, database schema, profile format and configuration are unchanged; 0.1.0, 0.1.1 and 0.1.2 clients and servers work together, and existing profiles and state directories keep working. The verification confirmed the 0.1.1 corrections and found the items below. Ten are corrected here; one (F-16) is documented as an open limitation.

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

* **F-16: memory use by peers that have not been admitted.** F-09 made memory follow the bytes received rather than an announced length, but there is still no upper limit before a peer is admitted. A sender with enough bandwidth (about 200 Mbit/s or more in the laboratory) can drive the transport's memory to the service's limit; systemd then restarts it within seconds. A correct fix needs a bound inside the transport that does not break large legitimate uploads, which is left to a later release. **Until then, limit the number of simultaneous connections per source in a firewall in front of a public listener.** In the laboratory a limit on simultaneous connections per source protected the service from this and from the F-01 flood; a limit on the connection *rate* did not, because a peer that holds the specification keeps each connection for up to 40 seconds.
* **A sustained flood can still fill the 64 slots.** Service returns within about 10 seconds of the last idle connection, or about 40 seconds if the peers hold the specification. The same per-source connection limit is the mitigation.
* **F-05, specifications without encryption.** The checker accepts a hand-made specification that has no crypto section. UPGen does not produce these. The inner TLS session still protects the content; an observer sees only that TLS is in use and the fixed name `relay.internal`.
* The Windows package has been run under Wine and not on Windows itself.

### Upgrading

Server: install 0.1.2 in a new directory, back up the state directory, then start 0.1.2 with the same state directory. The server benefits most, from F-10, F-13 and F-16's guidance. Clients: replace the application. Saved profiles stay where they are.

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
