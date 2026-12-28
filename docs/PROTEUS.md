# Proteus in this project

[Proteus](https://github.com/unblockable/proteus) is a Rust program by Wails, Jansen, Johnson, Sherr and contributors. It reads a protocol specification and speaks that protocol over TCP. Its authors call it experimental and do not recommend it for security-critical applications.

The copy in `vendor/proteus/` is identical to revision `75ba9f4`, version 0.3.0. The build script applies the changes of this project to a temporary copy, so the original stays readable next to them.

## Why an adapter is necessary

Proteus can already work as a proxy: its server connects to every destination that a client names. For a service with user accounts that is too much. Everybody with the specification could use the server, without a token and without rules.

`protocol/fixed.rs` therefore adds the subcommand `proteus fixed`:

```text
proteus fixed server SPEC --listen PUBLIC:PORT --connect 127.0.0.1:GATEWAY
proteus fixed client SPEC --listen 127.0.0.1:PORT --connect SERVER:PORT
```

* The target is given at the start and cannot be changed by a peer.
* The local side must be a loopback address. Otherwise the program does not start.
* It accepts 64 connections at the same time.
* On the server, a connection must reach the gateway within 10 seconds. After the gateway has finished, the other side has 30 seconds to take the last data. No connection lives longer than one hour.
* The program prints `READY` and its address when it is listening, and ends when its standard input is closed.

## All changes to the original

| File | Change | Reason |
|---|---|---|
| `protocol/fixed.rs` | new subcommand | see above; the time limits correct F-01 |
| `protocol/dispatch.patch` | registers the subcommand | |
| `protocol/bounded-read.patch` | reserves memory for bytes that have arrived, not for an announced length | F-09 |
| `protocol/dependencies.patch` | Tokio 1.53.3, ChaCha20 0.10.2 | the original versions had a security notice and a withdrawn release |

The cipher code was not changed.

Since 0.1.4, `proteus.exe` in the Windows package is built from the same source with the same patches. Up to 0.1.3 it was the file of 0.1.0, without the corrections for F-01 and F-09. An earlier version of this page said that both concern the server role only. For F-09 that was wrong: client and server share this code.

## What the relay does not rely on

A look at the source code showed that the outer protocol is no replacement for TLS: a specification names ciphers, but the program uses ChaCha20-Poly1305 and Salsa20 internally; the key derivation ignores one of its inputs; and some fields are sent without authentication. This is a reading of the code, not a cryptographic review. The relay treats the outer protocol as shape, and protects identity and content with TLS 1.3 inside it.

## Open problem: F-16

Proteus has no upper limit for the memory that a sender can occupy before the gateway has accepted it. The service unit limits the memory of the whole server and restarts it, but the service is interrupted. A correction has to set a limit inside Proteus without breaking large uploads. Until then, only trusted networks should reach the data port. See the [security policy](../SECURITY.md#known-limitations).

## Check a specification or the program

```sh
bin/proteus --version
bin/proteus check tests/fixtures/candidate-702.psf --num-bytes 65536
```

`check` sends the given number of bytes through both roles in memory and compares them. It does not open a network connection.

The tests of the original project can be run on the changed copy: [development](DEVELOPMENT.md#rust-tests). With 0.1.4, 104 unit tests and 11 tests with sample files passed. The larger system tests of Proteus need Shadow, TGen and Tor and were not run.
