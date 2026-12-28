# Proteus Relay

Proteus Relay is designed for **censorship evasion and circumvention**, and to offer **anonymity**. It sends the traffic of an application through a server of your own. The network you use then sees only this server, and so does the website you open.

**This is not guaranteed:** nobody independent has tested the project yet.

**Release:** v0.1.4, 28 December 2026 · **Status:** research prototype, partially verified · [Download](../../releases/tag/v0.1.4) · [Documentation](docs/README.md) · [Changelog](CHANGELOG.md)

![Recording: a request fails while the client is disconnected, then HTTP and HTTPS requests succeed through the relay, a forbidden destination is refused, and access ends after the administrator revokes the device](docs/assets/screenshots/demo.gif)

*A real run on Linux, recorded with v0.1.3. Test websites, server and client are on one computer. How to repeat it: [demonstration script](docs/demo/DEMO_SCRIPT.md).*

## In simple words

Normally your device connects to a website directly. That tells two sides something about you:

* **The network you use**, for example at school, at work or from your Internet provider, sees which website you open. It can also block that website.
* **The website** sees the Internet address of your device.

Proteus Relay puts a server in between, and this server is your own:

```mermaid
flowchart LR
  A["Your device"] ==>|"encrypted"| B["Your relay server"] -->|"normal request"| C["Website"]
  C ~~~ X[" "]
  style X fill:none,stroke:none
```

1. An application on your device, for example a browser, gives its request to Proteus Relay.
2. Proteus Relay encrypts the request and sends it to your relay server.
3. The relay server opens the website and sends the answer back the same way.

It is like putting a letter into a second envelope and sending it to a friend. Your friend takes the letter out and posts it for you. Your post office sees only a letter to your friend, and the receiver sees only a letter from your friend.

One more thing is special. Computers talk to each other in fixed languages, called protocols, and filters can recognize the well-known ones. For the way to your relay server, Proteus Relay uses a protocol that a program has invented, so that a filter finds nothing it knows.

### What it is designed for

**Censorship evasion and circumvention.** Some networks and countries block websites, and also the usual tools for getting around the block. Proteus Relay is designed to get past such blocks: the network should see only a connection to your server, and this connection should not look like one of the usual tools.

**Anonymity at both ends.** Whoever watches the connection should see only the relay server:

| Who is watching | Sees | Does not see |
|---|---|---|
| Somebody on your side, for example your network | your device talking to the relay server | which website you open |
| The website, or somebody on its side | a request from the relay server | the address of your device |

**There is no guarantee.** Proteus Relay is a research prototype. In an isolated test network, both ends saw exactly what the table says ([how it was tested](#verification)). But nobody independent has tested or audited the project, and nobody has tried it against real censorship.

It also does not hide everything. Whoever runs the server can see which device opens which website. Your network can see when you use the server and how much. If the server is rented in your name, its address can lead to you. Read the [known limitations](#known-limitations) before you use it, and do not rely on it if your safety depends on it.

## Technical description

A self-hosted TCP relay for single applications. Between client and server, the traffic uses a network protocol that [UPGen](https://github.com/unblockable/upgen) generated and [Proteus](https://github.com/unblockable/proteus) runs. A TLS 1.3 connection inside that protocol identifies the server and protects the data.

UPGen and Proteus are research software: one generates network protocols, the other executes them. This project puts both into a complete small service and shows what such a service needs around the protocol: access control for each device, forwarding rules, administration, clients, tests and an honest list of open problems.

It can do this today:

* **Relay single applications.** An application that supports SOCKS5 sends its TCP traffic through the relay. Everything else on the computer keeps its normal route.
* **Use a generated protocol.** Each server runs one protocol specification made by UPGen. The administrator can replace it.
* **Give access to devices, one by one.** Each device gets an encrypted profile file with an expiry date. After a device is revoked, new connections are refused at once and open ones end within about a second.
* **Forward by strict rules.** The server connects only to public addresses on TCP ports 80 and 443. It checks every address that a name resolves to and refuses private, local and reserved ones.
* **Be administered.** A web dashboard and an HTTPS API with an administrator role and a read-only role listen on the server itself only. A command line covers the rest, including backup and restore.
* **Run on a desktop.** There is a graphical client for Linux and Windows, and a command-line client.

It is not a VPN. It does not carry UDP, it does not route a whole computer, and an observer can still see which two addresses communicate, when, and how much.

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
  W ~~~ X1[" "] ~~~ X2[" "]
  style X1 fill:none,stroke:none
  style X2 fill:none,stroke:none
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

| Part | Supported platforms |
|---|---|
| Server | Linux, x86-64 (Ubuntu 24.04) |
| Client | Linux, x86-64 (Ubuntu 24.04) and Windows 11, x64 |

## Verification

**How it was tested.** The real programs ran in an isolated network on one Linux computer. It contained two clients, a router, the relay server, an internal network, and websites and name servers that played the Internet. Nothing in it could reach the real Internet. Test programs and a real browser sent requests through the relay, and every answer was compared with the expected one. The traffic was recorded on both sides of the server. The desktop programs were operated automatically with mouse and keyboard, the Windows client on one real Windows 11 computer and also on Linux with Wine, which runs Windows programs there. The finished download files were opened too, to check which libraries are inside and where they come from.

**What was tested on Linux:**

| Area | What was checked |
|---|---|
| Traffic | HTTP, HTTPS and SOCKS5 requests, uploads, downloads up to 100 MiB, a real browser |
| Both ends | The network next to the client sees only the relay server and nothing readable. The website sees only the address of the relay server. |
| Rules | The server refuses private, local and reserved addresses and all ports except 80 and 443, also when a name leads there |
| Access | Wrong passwords and codes, expired and revoked devices, the two administrator roles |
| Attacks | Data changed on the way, a false server, damaged profile files, random and hostile input |
| Administration | Dashboard, API, command line, database, backup and restore |
| Desktop client | Import, connect, transfers, disconnect, a server that disappears, a device that is revoked |
| Long and slow connections | 15 minutes of mixed traffic, a session of one hour, slow networks and networks that lose data |
| Generated protocols | 48 newly generated protocols, 14 of them used in the complete relay |
| Old versions | Clients and servers of 0.1.0, 0.1.2 and 0.1.3 together with 0.1.4 |

**Results:**

| What was tested for v0.1.4 | Result |
|---|---|
| The changed parts: generator, OpenSSL in both desktop programs, check of specifications | 51 passed, 0 failed, 2 without a verdict |
| Isolated laboratory and project tests on one Linux computer | 370 passed, 1 failed, 1 blocked, 26 without a verdict |
| Windows client under Wine, on Linux | 55 passed, 0 failed, 9 without a verdict |
| Windows client on one Windows 11 computer | 46 passed, 0 failed, 6 without a verdict |

"Without a verdict" are measurements and observations. The failed check: the management API answers with error 500 instead of 422 to certain invalid numbers and characters from an administrator.

All results, and what was not tested: [verification](docs/VERIFICATION.md).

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

Parts of the code, the tests and the documentation were written with the help of Claude Opus 5.6.

## License

The project's own code and documents are available under the [BSD 3-Clause License](LICENSE): you may use, change and distribute them, also in other products, as long as you keep the notice and do not advertise with the names of the authors. There is no warranty.

UPGen, Proteus and all other third-party parts keep their own licenses. See [third-party notices](THIRD_PARTY_NOTICES.md).
