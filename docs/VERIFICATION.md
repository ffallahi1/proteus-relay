# Verification and release history

## Assessment

Proteus Relay 0.1.3 is a **partially verified research prototype**.

One party wrote, corrected and tested the program. That is useful, but it is **not an independent audit**. A test shows that something worked in one environment. It does not prove that there are no other errors.

## Results for 0.1.3

| Where | Passed | Failed | Blocked | No verdict |
|---|---|---|---|---|
| Isolated laboratory, Linux | 508 | 1 | 1 | 40 |
| One Windows 11 computer | 39 | 0 | 0 | 10 |

"No verdict" are measurements and observations.

**The failed check:** the management API answers with error 500 instead of 422 to `NaN` as a number and to one invalid character. Only an administrator can send this. Nothing is stored.

**The blocked check:** the documented command for the specification generator could not finish, because the test network did not allow the download server for the pinned PyTorch file. The generator itself was tested with the same PyTorch version from another source: 48 of 48 runs gave a file, and Proteus accepted 33 of them.

### Laboratory

The laboratory consisted of Linux network namespaces on one computer: two clients, a router, the server, an internal network, and web and name servers that played the Internet. It had no connection to the real Internet. A virtual machine with Ubuntu 24.04 and systemd was used for the service tests.

| Area | Result |
|---|---|
| Specifications, transport, SOCKS5, HTTP, HTTPS, a real browser | 101 passed, 1 blocked |
| Rules for destinations, network controls | 79 passed |
| API, dashboard, command line | 57 passed, 1 failed |
| Database, backup, restore | 19 passed |
| Linux desktop program on clean Ubuntu systems | 41 passed |
| Windows package under Wine | 13 passed |
| Security tests | 19 passed |
| Endurance, time limits, slow networks | 14 passed |
| Performance | 1 passed |
| Archives and dependencies | 14 passed |
| Service on Ubuntu 24.04, documents | 22 passed |
| The project's own tests | 18 passed |
| Compatibility with 0.1.0, 0.1.1 and 0.1.2 | 24 passed |
| Corrections of 0.1.1 | 64 passed |
| F-10 and a sustained connection flood | 22 passed |

### Windows 11

One computer with Windows 11 Home x64, version 26H2, a standard user account, 125 % display scaling, Defender and Smart App Control on. The server ran on the same computer.

| Area | Checked |
|---|---|
| Start and profile | Start through Windows, file dialog, wrong unlock code, import, removal |
| Connection | HTTP, HTTPS, names resolved at the server, Windows' own `curl.exe`, password needed, only loopback sockets, no UDP |
| Transfers | 64 MiB download, 16 MiB upload, eight downloads at once, slow transfers in both directions, three specifications |
| End of a session | Disconnect, Disconnect during a paused download, device revoked, server gone, window closed, program ended by force, simulated sign-out |
| Use | Keyboard only, restart with a saved profile, port in use, wrong port |
| Files | Access rights of the profile folder and of the temporary specification |

## Not verified

* Docker and Compose
* Building the Windows program
* Windows: a ZIP file downloaded with a browser, a real sign-out, sleep, a change of network, screen readers, Windows 10, Windows on Arm, more than one computer, a server on another computer
* Linux: a full desktop session (the tests used a virtual X11 screen), other distributions
* Cryptographic design, traffic analysis, resistance to real censorship
* High load over days, real networks with filtering
* The complete generator command (see above)

Open problems are in the [security policy](../SECURITY.md#known-limitations).

## Speed

These are measurements on single computers, not promises.

| Measurement | Result |
|---|---|
| Linux, everything on one computer, 0.1.0: download of 4 MiB | 178 MiB/s through the relay, 707 MiB/s directly |
| The same: time to connect | 7.5 ms through the relay, 1.2 ms directly |
| Memory of the server processes, 0.1.0 | about 68 MiB idle, about 0.2 MiB more per open session |
| Windows 11, through the window | 1.1 MiB/s download, 1.7 MiB/s upload |
| Windows 11, the same client without the window | about 24 MiB/s |

`scripts/benchmark.py` repeats the first measurement.

## Release history

| Version | Date | Content |
|---|---|---|
| **0.1.3** | 25 December 2026 | Current. Corrects two mistakes of 0.1.2 and wrong statements in its documents; the decrypted specification no longer stays on disk. |
| 0.1.2 | 25 December 2026 | Ten corrections after a second verification. Replaced, because it introduced two new mistakes. |
| 0.1.1 | 25 December 2026 | Six corrections, three of them severe |
| 0.1.0 | 25 November 2026 | First release. Do not use it. |

Details with the numbers of all findings: [changelog](../CHANGELOG.md).

The versions 0.1.0 to 0.1.3 were made as archives before this repository existed. The Git history contains the source of 0.1.0, 0.1.2 and 0.1.3 as imports of these archives. 0.1.1 has no commit of its own.

## Does this repository match the release?

The program files in the repository are those of the archive `proteus-relay-0.1.3.zip`, byte for byte. Only documents, GitHub files, ignore rules and license texts were added or changed. To check this, unpack the archive next to the clone and compare the folders:

```sh
for d in relay protocol scripts tests deployment vendor; do diff -r proteus-relay-0.1.3/$d proteus-relay/$d && echo "$d: identical"; done
```

The archive also contains the raw records of older test runs in `evidence/`. They are not in the repository, except for one file that a script needs.

## Repeat the tests

* By hand: [lab testing](LAB_TESTING.md)
* Automated: [development](DEVELOPMENT.md#tests)
