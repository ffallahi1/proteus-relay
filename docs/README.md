# Documentation

These pages describe v0.1.4. Start with the [README](../README.md) for a short overview.

## I want to …

| Goal | Page |
|---|---|
| install something | [Installation](INSTALLATION.md) |
| run a server or the client on Linux | [Linux](LINUX.md) |
| use the client on Windows 11 | [Windows](WINDOWS.md) |
| show the project to somebody | [Demonstration script](demo/DEMO_SCRIPT.md), [recording plan](demo/RECORDING_PLAN.md) |
| test it myself | [Lab testing](LAB_TESTING.md) |
| solve a problem | [Troubleshooting](TROUBLESHOOTING.md), [FAQ](FAQ.md) |
| know the risks | [Security policy and known limitations](../SECURITY.md) |

## How it works

| Page | Content |
|---|---|
| [Architecture](ARCHITECTURE.md) | The complete system, processes, trust boundaries |
| [Components](COMPONENTS.md) | Every part and its files |
| [Client and server communication](COMMUNICATION.md) | One connection step by step, message format |
| [UPGen](UPGEN.md) | The protocol generator, and how to make and change a specification |
| [Proteus](PROTEUS.md) | The transport program and the changes made to it |
| [SOCKS5, HTTP and HTTPS](PROXY_BEHAVIOR.md) | What applications see, which destinations are allowed |
| [API and dashboard](API_AND_DASHBOARD.md) | Administration, roles, requests |

## Reference and operation

| Page | Content |
|---|---|
| [Configuration](CONFIGURATION.md) | All commands, ports and limits |
| [Operation](OPERATIONS.md) | Backup, update, certificate, records |
| [Security and limitations](SECURITY_AND_LIMITATIONS.md) | What is protected, who can see what |
| [Verification and release history](VERIFICATION.md) | What was tested, by whom, and what was not |
| [Development](DEVELOPMENT.md) | Build, test, change, release |
| [Pictures](assets/README.md) | Screenshots and diagrams, and how they were made |

Also: [changelog](../CHANGELOG.md), [contributing](../CONTRIBUTING.md), [third-party notices](../THIRD_PARTY_NOTICES.md).

## Words used here

| Word | Meaning |
|---|---|
| Specification, PSF | File that describes a network protocol. UPGen writes it, Proteus speaks it. |
| Transport | The two Proteus programs and the connection between them |
| Gateway | The part of the server that checks devices and destinations |
| Profile | Encrypted file that gives one device access to one server |
| Unlock code | Random code that opens a profile |
| Device token | Secret inside a profile that identifies the device |
| Session | One connection of an application through the relay |
| Lab mode | Server setting for tests on one computer |
