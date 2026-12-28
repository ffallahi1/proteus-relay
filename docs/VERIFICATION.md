# Verification and release history

## Assessment

Proteus Relay 0.1.4 is a **partially verified research prototype**.

One party wrote, corrected and tested the program. That is useful, but it is **not an independent audit**. A test shows that something worked in one environment. It does not prove that there are no other errors.

## Results for 0.1.4

| Where | Passed | Failed | Blocked | No verdict |
|---|---|---|---|---|
| Parts that changed: generator, OpenSSL in both desktop programs, check of specifications | 51 | 0 | 0 | 2 |
| Isolated laboratory and project tests, Linux | 370 | 1 | 1 | 26 |
| Windows client under Wine, on Linux | 55 | 0 | 0 | 9 |
| Windows client on one Windows 11 computer | 46 | 0 | 0 | 6 |

"No verdict" are measurements and observations.

**The failed check:** the management API answers with error 500 instead of 422 to `NaN` as a number and to one invalid character. Only an administrator can send this. Nothing is stored. It is the same as in 0.1.3.

**The blocked check:** the documented command for the specification generator needs a file from the download server of PyTorch, which the test network does not allow. The generator itself was tested with the same PyTorch version from another source: 48 of 48 runs gave a file, and Proteus accepted 33 of them.

### Laboratory

The laboratory consisted of Linux network namespaces on one computer: two clients, a router, the server, an internal network, and web and name servers that played the Internet. It had no connection to the real Internet.

| Area | Result |
|---|---|
| Specification generator | 12 passed, 1 blocked |
| SOCKS5, HTTP, HTTPS, a real browser | 68 passed |
| Rules for destinations, network controls | 79 passed |
| API, dashboard, command line | 57 passed, 1 failed |
| Database, backup, restore | 19 passed |
| Linux desktop program | 25 passed |
| Security tests | 20 passed |
| What the network and the website see | 5 passed |
| Endurance, time limits, slow networks | 14 passed |
| Performance | 1 passed |
| The project's own tests | 18 passed |
| Compatibility with 0.1.0, 0.1.2 and 0.1.3 | 24 passed |
| Corrections of earlier versions | 28 passed |

Not repeated for 0.1.4, because the Linux transport `bin/proteus` and the service files are the same as in 0.1.3: the tests of the transport alone, connection floods, and the service on Ubuntu 24.04 with systemd in a virtual machine. They passed with 0.1.3.

#### Both ends

A program on the client computer requested one page over HTTP and one over HTTPS, first directly and then through the relay. The traffic was recorded next to the client and in front of the websites.

| | Directly | Through the relay |
|---|---|---|
| Next to the client | packets to the name server and to both websites, and the address of the HTTP page is readable | packets to the relay server only, no readable name or address of a page |
| At the websites | address of the client | address of the relay server only |
| Name server | asked by the client | asked by the relay server |

This shows what the two ends see in one network. It is not a test of traffic analysis or of real censorship.

### Windows 11

v0.1.4 passed 46 checks on 28 December 2026, on one computer with Windows 11 Home x64, version 26H2, a standard user account, 125 % display scaling, Defender and Smart App Control on. The server ran on the same computer. v0.1.3 had passed 39 checks there.

After this test only the copyright line and documents in the package changed. All program files are the tested ones.

| Area | Checked |
|---|---|
| Start and profile | Start through Windows, file dialog, wrong unlock code, import, removal |
| Connection | HTTP, HTTPS, names resolved at the server, Windows' own `curl.exe`, password needed, only loopback sockets, no UDP |
| Transfers | 64 MiB download, 16 MiB upload, eight downloads at once, slow transfers in both directions, three specifications |
| End of a session | Disconnect, Disconnect during a paused download, device revoked, server gone, window closed, program ended by force, simulated sign-out |
| Use | Keyboard only, restart with a saved profile, port in use, wrong port |
| Files | Access rights of the profile folder and of the temporary specification |
| Libraries | OpenSSL 3.5.10 from the package and no library from elsewhere, refusal of wrong and expired certificates |
| Old version | Client of 0.1.4 with a server of 0.1.3, and the other way round |

## Not verified

* Docker and Compose
* Building the programs on Windows itself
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
| **0.1.4** | 28 December 2026 | Current. Security release: newer OpenSSL and other libraries, nine corrections, a license. |
| 0.1.3 | 25 December 2026 | Corrects two mistakes of 0.1.2 and wrong statements in its documents; the decrypted specification no longer stays on disk. |
| 0.1.2 | 25 December 2026 | Ten corrections after a second verification. Replaced, because it introduced two new mistakes. |
| 0.1.1 | 25 December 2026 | Six corrections, three of them severe |
| 0.1.0 | 25 November 2026 | First release. Do not use it. |

Details with the numbers of all findings: [changelog](../CHANGELOG.md).

The versions 0.1.0 to 0.1.3 were made as archives before this repository existed. The Git history contains the source of 0.1.0, 0.1.2 and 0.1.3 as imports of these archives. 0.1.1 has no commit of its own.

## Does this repository match the release?

The archive `proteus-relay-0.1.4.zip` contains the files of this repository, the built programs `bin/proteus` and `packages/ProteusRelay`, the Python package and a list of checksums. The documents in the repository can be newer. To compare, unpack the archive next to the clone:

```sh
for d in relay protocol scripts tests deployment vendor; do diff -r proteus-relay-0.1.4/$d proteus-relay/$d && echo "$d: identical"; done
```

Every file of the archive is listed in its `SHA256SUMS.txt`.

## Repeat the tests

* By hand: [lab testing](LAB_TESTING.md)
* Automated: [development](DEVELOPMENT.md#tests)
