# Proteus Relay 0.1.3

**Functional research prototype — not independently validated for production use.**

This repository contains a self-hosted, per-application TCP proxy. The Linux desktop app accepts an encrypted device profile and exposes a SOCKS5 listener on the same computer. A Rust process at each end runs an actual UPGen-generated specification. A TLS 1.3 connection inside that transport authenticates the gateway and protects the request, device credential and application data. The administrator can revoke one device without replacing the transport configuration for everyone.

## Try it on one Linux computer

The included binaries were built on **Ubuntu 24.04 LTS x86-64** (glibc 2.39); the transport needs glibc 2.34 or newer and the desktop 2.35 or newer. Use a graphical Linux session for the desktop app. For the server, install Git, curl, uv and CPython 3.12, or allow uv to install Python 3.12. In the extracted repository run the following commands.

```sh
chmod +x run scripts/install.sh bin/proteus packages/ProteusRelay
sh scripts/install.sh
.venv/bin/python scripts/demo.py
```

1. Leave the demo terminal open. It prints a temporary profile path, its unlock code and the address of a local HTTP test page. It generates credentials specifically for that run.
2. Open **packages/ProteusRelay**. Choose **Import profile**, choose the printed file and enter its unlock code. Choose **Connect** and unlock the profile again. The app stores only the encrypted file between sessions.
3. Set an application to **SOCKS5, 127.0.0.1, port 1080**, with remote DNS. Select **Proxy details** to see the local username and password. For a browser lacking SOCKS password support, disconnect first, select **Allow all apps on this computer without a password**, and reconnect. Use that setting only on a trusted single-user machine.
4. Open the local test URL through the proxy. With curl, the following command prompts for the local password. Substitute the origin port printed by the demo. Clearing the no-proxy list matters because many machines bypass proxies for localhost.
   
   ```sh
   curl --noproxy '' --socks5-hostname 127.0.0.1:1080 --proxy-user relay http://localhost:ORIGIN_PORT/
   ```

5. Choose **Disconnect**, then press Ctrl+C in the demo terminal. Its server, test endpoint and temporary credentials are discarded. Use **Remove profile** to delete the desktop's saved copy.

The demo grants access only to its controlled local endpoint. For a persistent installation with public web egress, generate a private specification and follow the [server guide](docs/SERVER_INSTALLATION.md). Research fixtures in `tests/fixtures/` contain public test material. Use fresh generation for a private instance.

## What has been verified

The unmodified upstream runtimes transferred random bytes over real TCP sockets with three separate generated specifications. The integrated service carried HTTP, HTTPS and concurrent streams. Tests exercised remote DNS, half-close, credential expiry, active revocation, destination checks, restart, management permissions, backup and restore. The release includes a Linux desktop executable, Linux transport binary, server wheel, source, tests and build scripts. Version 0.1.1 corrected six defects, three of them severe; version 0.1.2 corrected ten more, found when 0.1.1 was verified again; version 0.1.3 corrects two mistakes introduced by 0.1.2, removes the decrypted specification from the disk right after Connect and takes back wrong statements in the documents. One defect remains open (F-16). See the [changelog](docs/CHANGELOG.md). A separate archive holds the portable Windows client, which was tested on Windows 11. See the [release verification](docs/RELEASE_STATUS.md), [test evidence](evidence/) and [performance measurements](docs/PERFORMANCE.md).

## Operator and developer guides

| Task | Guide |
|---|---|
| Install the desktop and configure an application | [Client installation](docs/CLIENT_INSTALLATION.md) |
| Set up the server and dashboard | [Server installation](docs/SERVER_INSTALLATION.md) |
| Generate, test and rotate a specification | [Protocol integration](docs/PROTOCOL_INTEGRATION.md) |
| Manage users, backups and updates | [Operations](docs/OPERATIONS.md) |
| Inspect commands, limits and environment | [Configuration](docs/CONFIGURATION.md) |
| Understand the data path and state transitions | [Architecture](docs/ARCHITECTURE.md) |
| Understand upstream behavior and research assumptions | [Upstream analysis](docs/UPSTREAM_ANALYSIS.md) |
| Evaluate risks | [Security model](docs/SECURITY_MODEL.md), [threat model](docs/THREAT_MODEL.md), [privacy](docs/PRIVACY.md), [review](docs/SECURITY_REVIEW.md) |
| Reproduce or extend the project | [Testing](docs/TESTING.md), [development](docs/DEVELOPER_GUIDE.md), [API](docs/API.md) |
| See what changed and what is still open | [Changelog](docs/CHANGELOG.md) |
| Diagnose connection failures | [Troubleshooting](docs/TROUBLESHOOTING.md) |

A restore invalidates device credentials from the backup. An administrator must issue fresh profiles before restored users can reconnect. Browser traffic outside the configured proxy, UDP, WebRTC and applications using their own DNS can use the ordinary network. A relay operator can observe destination addresses. Real-world censorship resistance, anonymity, capacity under attack and operational suitability for at-risk users remain unverified.
