# Proteus Relay

A self-hosted TCP relay for single applications. Between client and server, the traffic uses a network protocol that [UPGen](https://github.com/unblockable/upgen) generated and [Proteus](https://github.com/unblockable/proteus) runs. A TLS 1.3 connection inside that protocol identifies the server and protects the data.

**Release:** v0.1.4, 28 December 2026 · **Status:** research prototype, partially verified · [Download](../../releases/tag/v0.1.4) · [Documentation](docs/README.md) · [Changelog](CHANGELOG.md)

> [!WARNING]
> **Do not run the server on a public address.** A sender without any credentials can make the transport use more and more memory (open issue F-16). No tested protection exists. The project has not been audited independently, and nobody has examined its cryptographic design or its resistance to traffic analysis or real censorship. Use it in a lab or on a private network. See [known limitations](SECURITY.md#known-limitations).

![Recording: a request fails while the client is disconnected, then HTTP and HTTPS requests succeed through the relay, a forbidden destination is refused, and access ends after the administrator revokes the device](docs/assets/screenshots/demo.gif)

*A real run on Linux, recorded with v0.1.3. Test websites, server and client are on one computer. How to repeat it: [demonstration script](docs/demo/DEMO_SCRIPT.md).*

## What it is for

UPGen and Proteus are research software: one generates network protocols, the other executes them. This project puts both into a complete small service and shows what such a service needs around the protocol: access control for each device, forwarding rules, administration, clients, tests and an honest list of open problems.

It can do this today:

* **Relay single applications.** An application that supports SOCKS5 sends its TCP traffic through the relay. Everything else on the computer keeps its normal route.
* **Use a generated protocol.** Each server runs one protocol specification made by UPGen. The administrator can replace it.
* **Give access to devices, one by one.** Each device gets an encrypted profile file with an expiry date. After a device is revoked, new connections are refused at once and open ones end within about a second.
* **Forward by strict rules.** The server connects only to public addresses on TCP ports 80 and 443. It checks every address that a name resolves to and refuses private, local and reserved ones.
* **Be administered.** A web dashboard and an HTTPS API with an administrator role and a read-only role listen on the server itself only. A command line covers the rest, including backup and restore.
* **Run on a desktop.** There is a graphical client for Linux and Windows, and a command-line client.

It is not a VPN and not an anonymity tool. It does not carry UDP, it does not route a whole computer, and an observer can still see which two addresses communicate, when, and how much.

## How it works

```mermaid
flowchart LR
  subgraph C["Client computer"]
    A["Application"] -->|SOCKS5| B["Relay<br/>client"]
    B -->|TLS 1.3| P1["Proteus<br/>client"]
  end
  subgraph S["Server computer"]
    P2["Proteus<br/>server"] -->|TLS 1.3| G["Gateway"]
  end
  P1 ==>|"generated<br/>protocol"| P2
  G -->|"TCP 80<br/>or 443"| W["Website"]
```

1. The administrator generates a protocol specification, activates it on the server and issues a profile for each device. The profile contains the same specification, the server's certificate and a secret token for this device.
2. The client opens a SOCKS5 proxy on `127.0.0.1`. An application is set to use this proxy.
3. For each connection the client starts a Proteus connection to the server, and inside it a TLS 1.3 connection to the gateway. It checks the server's certificate before it sends the device token.
4. The gateway checks the token, resolves the name, checks the destination and connects.

More: [architecture](docs/ARCHITECTURE.md), [client and server communication](docs/COMMUNICATION.md), [SOCKS5, HTTP and HTTPS](docs/PROXY_BEHAVIOR.md).

## Download

| File on the [release page](../../releases/tag/v0.1.4) | Contents |
|---|---|
| `proteus-relay-0.1.4.zip` | Source, server, Linux client and built Linux programs |
| `proteus-relay-windows-x64-0.1.4.zip` | Windows client, ready to run, not signed |
| `SHA256SUMS.txt` | Checksums |

Compare the checksum before you use a file: [how to verify a download](docs/INSTALLATION.md#verify-the-download).

## Quick start on one Linux computer

You need Ubuntu 24.04 or a similar x86-64 system with a graphical desktop, `unzip`, `curl` and [uv](https://docs.astral.sh/uv/getting-started/installation/). `install.sh` downloads the pinned Python packages into the folder `.venv`. The demo listens on this computer only and deletes its data at the end.

```sh
unzip proteus-relay-0.1.4.zip
cd proteus-relay-0.1.4
sh scripts/install.sh
.venv/bin/python scripts/demo.py
```

The demo prints a profile file, its unlock code and the address of a local test page. Leave it running.

1. Open `packages/ProteusRelay`. Choose **Import profile**, select the printed file and enter the unlock code.
2. Choose **Connect** and enter the unlock code again. The window shows **Connected**.
3. Choose **Proxy details** to see the password of the local proxy. Then request the test page through the relay in a second terminal. Replace `PORT` with the port of the printed test page:

   ```sh
   curl --noproxy '' --socks5-hostname 127.0.0.1:1080 --proxy-user relay http://localhost:PORT/
   ```

   curl asks for the password and prints: `Your application reached the local test page through Proteus Relay.`
4. Choose **Disconnect** and press Ctrl+C in the terminal of the demo.

Next steps: [install a server](docs/LINUX.md), [use the Windows client](docs/WINDOWS.md), [build from a Git clone](docs/INSTALLATION.md#build-from-a-git-clone).

## What it looks like

| Windows 11 client | Dashboard |
|---|---|
| <img src="docs/assets/screenshots/windows-client.png" width="380" alt="Windows client, connected, with counters for sent and received bytes"> | <img src="docs/assets/screenshots/dashboard.png" width="440" alt="Dashboard with users, devices, expiry dates and revoke buttons"> |

These pictures were taken with v0.1.3. v0.1.4 looks the same. [All pictures and how they were made](docs/assets/README.md).

## Platforms

| Platform | State |
|---|---|
| Server on Ubuntu 24.04, x86-64 | Tested. As a systemd service in a virtual machine: v0.1.3 |
| Client on Ubuntu 24.04, x86-64 | Tested on a virtual X11 screen |
| Client on Windows 11, x64 | v0.1.3 was tested on **one** computer. v0.1.4: see the [release notes](../../releases/tag/v0.1.4) |
| Server with Docker or Compose | Files included, **not tested** |
| Other Linux distributions, Windows 10, Windows on Arm, macOS | **Not tested** |

## Verification

| What was tested for v0.1.4 | Result |
|---|---|
| The changed parts: generator, OpenSSL in both desktop programs, check of specifications | 49 passed, 0 failed, 2 without a verdict |
| Isolated laboratory and project tests on one Linux computer | 365 passed, 1 failed, 1 blocked, 26 without a verdict |
| Windows package under Wine, on Linux | 55 passed, 0 failed, 9 without a verdict |
| One Windows 11 computer | v0.1.3: 39 passed, 0 failed. v0.1.4: see the [release notes](../../releases/tag/v0.1.4) |

The failed check: the management API answers with error 500 instead of 422 to certain invalid numbers and characters from an administrator. The blocked check: the test network could not download the pinned PyTorch file for the specification generator.

The project tested itself: the same party wrote, corrected and tested the code. Read what the results cover and what they do not in [verification](docs/VERIFICATION.md).

## Known limitations

* **F-16, open:** memory use by senders that have not signed in. This is why the server must not be public.
* **F-10, partly open:** a receiver that needs more than 30 seconds for the last part of a transfer loses it without an error.
* A sustained flood of connections can occupy all 64 connection slots.
* The Windows program is not signed. Windows can warn about it or block it.
* Transfers through the desktop window are slow: about 1 MiB/s on the Windows 11 test computer.
* Not examined: cryptographic design, traffic analysis, real censorship, high load over days.

The complete list with explanations is in the [security policy](SECURITY.md#known-limitations).

## Technology

| Part | Used |
|---|---|
| Relay, gateway, API, command line | Python 3.12, asyncio, FastAPI, Uvicorn |
| Desktop client | Tk |
| Dashboard | HTML, CSS and JavaScript without a framework |
| Database | SQLite |
| Cryptography | TLS 1.3 from OpenSSL, the `cryptography` package, AES-256 encrypted ZIP profiles |
| Transport | Proteus 0.3.0 in Rust with a small adapter |
| Protocol generator | UPGen 0.1.0 |

## Repository

```text
relay/         Python program: client, gateway, API, dashboard, database, desktop window
protocol/      Rust adapter for Proteus, build patches, pinned versions
vendor/        unmodified copies of UPGen and Proteus at fixed revisions
scripts/       install, demo, build and check scripts
tests/         automated tests and three public test specifications
deployment/    systemd unit, Dockerfile, Compose file, starter for Windows
docs/          documentation, pictures, demonstration
licenses/      license texts of third parties
```

Built programs are not in the repository. They are files of the [release](../../releases).

## Documentation

Start with the [documentation overview](docs/README.md). Often needed: [installation](docs/INSTALLATION.md) · [Linux](docs/LINUX.md) · [Windows](docs/WINDOWS.md) · [configuration](docs/CONFIGURATION.md) · [troubleshooting](docs/TROUBLESHOOTING.md) · [FAQ](docs/FAQ.md) · [lab testing](docs/LAB_TESTING.md) · [development](docs/DEVELOPMENT.md)

## Contributing and security reports

Bug reports and corrections are welcome: [contributing](CONTRIBUTING.md). Please do **not** report security problems in public issues. The [security policy](SECURITY.md) says how to report them privately.

## Credits

The protocol research is not part of this project. UPGen and Proteus are the work of Ryan Wails, Rob Jansen, Aaron Johnson and Micah Sherr and the contributors of both repositories:

* Wails, Jansen, Johnson, Sherr: [Censorship Evasion with Unidentified Protocol Generation](https://www.usenix.org/conference/usenixsecurity25/presentation/wails), USENIX Security 2025
* Wails, Jansen, Johnson, Sherr: [Proteus: Programmable Protocols for Censorship Circumvention](https://www.petsymposium.org/foci/2023/foci-2023-0013.pdf), FOCI 2023

Unmodified copies of both programs are in `vendor/`. This project adds the relay around them and a small [adapter for Proteus](docs/PROTEUS.md). It is not affiliated with or endorsed by the authors or their institutions. Their results do not carry over to this relay.

## License

The project's own code and documents are available under the [BSD 3-Clause License](LICENSE): you may use, change and distribute them, also in other products, as long as you keep the notice and do not advertise with the names of the authors. There is no warranty.

UPGen, Proteus and all other third-party parts keep their own licenses. See [third-party notices](THIRD_PARTY_NOTICES.md).
