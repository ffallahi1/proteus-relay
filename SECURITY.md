# Security policy

## State of the project

Proteus Relay is a **research prototype**. It is partially verified and not made for production. Nobody outside the project has audited it. Do not rely on it if your safety depends on privacy or on getting around censorship.

**The source code on GitHub is public. The server must not be.** Everybody may read the code, and that is harmless. Running a server on a public address is something else: strangers can then send data to it, and F-16 below is unresolved. Run the server on one computer, in an isolated lab or on a private network that you control.

## Known limitations

State: v0.1.4, 28 December 2026.

### F-16: memory use by senders without access (open)

Severity: medium. The transport sets no upper limit for the memory that senders can occupy before the server has admitted them. They need no credentials. The service can reach its memory limit. systemd then restarts it, and all connections end.

**No tested protection exists.** Do not make the data port public, and allow it only for computers that need it. Fewer connections per source reduce the exposure at most. A correction needs a limit inside the transport that does not break large uploads. It has not been built.

### Other limitations

| Limitation | What you can do |
|---|---|
| **Connection flood** (F-01, remaining part; the original finding was rated high). A sustained flood of new connections can occupy all 64 connection slots. Service returns within 10 to 40 seconds after the flood ends. | In the laboratory, a firewall limit for simultaneous connections per source protected the service. A limit for the connection rate alone did not. |
| **End of slow transfers** (F-10, remaining part; the original finding was rated medium). A receiver that needs more than 30 seconds for the last part of a finished transfer loses it, without an error. In a test, 5 MiB arrived complete at 25 KiB/s and faster, but not at 18 KiB/s. | Compare checksums of important files. |
| **Finished sessions** (I-10) can stay open for up to 30 seconds and are then not counted in the limit of eight sessions per user. | – |
| **Old specifications without encryption** (F-05, low). Since 0.1.4, `stage` refuses a specification that does not encrypt the user data. One that an older version has loaded keeps working. UPGen does not produce these. TLS inside still protects the content. | If you once wrote a specification by hand, replace it by a generated one. |
| **Error 500** (I-01). The management API answers with error 500 instead of 422 to a few invalid inputs. Only the administrator can send them, and nothing is stored. | – |
| **Local programs can lock the administrator out for a moment.** After 20 wrong logins in a minute, the management page refuses everybody for the rest of that minute. It is reachable only on the server itself. | Let no strangers work on the server computer. |
| **Name lookups.** A device that has access can keep the server busy with slow name lookups and delay the requests of others. | Revoke the device. |
| **No signatures.** The Windows program and the archives are not signed. | Compare the [checksums](docs/INSTALLATION.md#verify-the-download). |

### Notices about dependencies

Checked on 27 December 2026 against the advisories of GitHub, the CVE List, RustSec, PyPI, Python and OpenSSL. Scanners can report the following although nothing can be corrected or needs to be:

**`curve25519-dalek` 4.1.3, in Proteus.** [RUSTSEC-2026-0620](https://rustsec.org/advisories/RUSTSEC-2026-0620). The error is in code for AVX-512 processors that only exists in builds with a nightly Rust compiler, and the notice says that X25519 is not affected. The released programs were built with stable Rust and do not contain this code.

**`black` 26.10.0, in the lock file of the specification generator.** CVE-2026-114134 concerns a GitHub Action of Black. The generator does not install the package.

**OpenSSL 3.5.10 and 4.1.1.** The desktop programs use 3.5.10, the newest release of the series with long-term support. `cryptography` contains 4.1.1. OpenSSL published three more notices of low severity on 22 December 2026 and announced corrected releases for 26 January 2027. This program does not use the affected functions.

**SQLite, Expat, zlib and bzip2 in the desktop programs.** There are known vulnerabilities for the versions inside, and no newer builds from the two sources that this project uses. The desktop programs do not read XML and do not open databases or archives of others, so nothing from outside reaches these functions.

**Python 3.12.16 and 3.13.18.** Python has published ten notices since October that are not corrected in these two series yet. The program does not use the affected functions.

**Packages in `vendor/`.** The files are unmodified copies of the original projects. The build uses the versions from `protocol/`.

### Not examined

* the cryptographic design and the outer protocol
* traffic analysis, and whether the relay can be recognized or blocked
* censorship systems and real filtering networks
* high load over days
* Docker and most versions of Linux and Windows. More in [verification](docs/VERIFICATION.md#not-verified)

What the relay protects and what it does not: [security and limitations](docs/SECURITY_AND_LIMITATIONS.md).

## Versions

Reports should be about the newest release. Older versions have severe known defects ([changelog](CHANGELOG.md)). Do not use them.

## Report a vulnerability

Please report security problems **privately**:

1. Open the **Security** tab of this repository.
2. Choose **Report a vulnerability**.

If the button is missing, open a normal issue that says only that you want to report a security problem. Do not describe the problem there.

Useful in a report: version, platform, what an attacker can achieve, and the steps to see it in a lab. Please do not send real credentials, private keys or data of other people.

**What you can expect.** This is a small project without a security team and without a bounty. Reports are read when there is time. There is no promise of a date, an answer or a correction. If a problem is confirmed, it is added to this page and to the changelog, whether or not a correction exists.

Problems in UPGen or Proteus themselves belong to their authors: [UPGen](https://github.com/unblockable/upgen), [Proteus](https://github.com/unblockable/proteus).

## Rules for testing

Test only computers, services and networks that you own or have written permission to test. Do load tests and disruptive tests only in an isolated lab. Never test against servers of other people, even if they run this software.
