# Components

What each part does and where it is in the repository. For the connections between them see [architecture](ARCHITECTURE.md).

## Relay program, `relay/`

| File | Task |
|---|---|
| `cli.py` | Command line for server and client. Starts the server: gateway, Proteus process and management in the right order, and stops everything when one of them fails or a stop signal arrives. Also backup and restore. |
| `client.py` | The client without a window. Opens the local SOCKS5 proxy, checks the user name and password of the application, and opens one connection to the server for each request. |
| `network.py` | The gateway and everything both sides share: address parsing, the framing of data, the rules for destinations, session limits and time limits. |
| `sidecar.py` | Starts the Proteus program, waits until it is ready, stops it, runs `proteus check` on a specification and looks whether the specification encrypts the user data. |
| `profile.py` | Creates and opens the encrypted device profiles and sets up TLS on both sides. |
| `store.py` | The SQLite database: users, devices, specifications, settings, staff passwords, history. Also creates the server's certificate and key. |
| `management.py` | HTTPS API and web server for the dashboard. |
| `dashboard.html`, `dashboard.js`, `dashboard.css` | The dashboard in the browser. |
| `desktop.py` | The desktop window (Tk) around `client.py`. The same file is used on Linux and Windows. |

## Transport, `protocol/` and `vendor/proteus/`

`vendor/proteus/` is an unmodified copy of Proteus. The build applies four small changes to a temporary copy:

| File | Change |
|---|---|
| `protocol/fixed.rs` | The adapter: a new subcommand `proteus fixed` with one fixed target, 64 connection slots and time limits |
| `protocol/dispatch.patch` | Registers the subcommand |
| `protocol/bounded-read.patch` | Memory for a record grows with the bytes that arrive, not with the announced length (F-09) |
| `protocol/dependencies.patch` | Newer versions of two Rust packages |

More in [Proteus in this project](PROTEUS.md).

## Protocol generator, `vendor/upgen/`

`vendor/upgen/` is an unmodified copy of UPGen. `scripts/generate.py` downloads the published example model, checks its checksum, runs UPGen and tests the result with Proteus. The generator runs on the administrator's computer. Neither server nor client needs it. More in [UPGen in this project](UPGEN.md).

## Scripts, `scripts/`

| Script | Task |
|---|---|
| `install.sh` | Installs the server and the command-line client into the folder `.venv` |
| `demo.py` | A complete temporary installation on one computer |
| `generate.py` | Generates and checks one protocol specification |
| `build_transport.py` | Builds `bin/proteus` from `vendor/proteus` and `protocol/` |
| `build_desktop.py`, `desktop_entry.py`, `linux-desktop.lock` | Build the single-file desktop program with PyInstaller |
| `build_windows.py` | Builds the Windows package on Linux, with the starter from `deployment/windows/` |
| `baseline.py` | Tests the Proteus program alone, without the relay |
| `desktop_test.py`, `packaged_test.py`, `dashboard_test.py` | Operate the real window, the built program and the dashboard |
| `benchmark.py` | Measures download speed and connection time |
| `check_secrets.py` | Searches the project's own files for passwords and keys |
| `license_inventory.py` | Collects license texts of the dependencies |

## State directory of the server

`init` creates it. The default is `relay-state`. Only the account that runs the server may read it.

| File | Contents |
|---|---|
| `relay.sqlite3` | Users, devices (only a hash of each token), specifications, settings, staff passwords (scrypt), history |
| `server.pem` | Self-signed certificate, valid for one year |
| `server.key` | Private key of the certificate. Whoever has it can pretend to be this server. |
| `tmp…/live.psf` | The running specification, present only while the server runs |

## Device profile

A profile (`*.upclient`) is a ZIP file with one entry, encrypted with AES-256. The unlock code is random (24 bytes) and is shown once. The entry contains: server name, address and port, device number, expiry date, device token, specification with its SHA-256, server certificate, and the password of the local SOCKS5 proxy.
