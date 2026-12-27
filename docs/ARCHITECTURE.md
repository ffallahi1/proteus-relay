# Architecture

This page shows how the parts of Proteus Relay fit together. [Components](COMPONENTS.md) describes each part, and [client and server communication](COMMUNICATION.md) follows one connection step by step.

## The complete system

```mermaid
flowchart TB
  subgraph clt["Client computer"]
    app["Application"]
    rc["Relay client<br/>127.0.0.1:1080"]
    pc["Proteus client<br/>loopback"]
    app -->|"SOCKS5"| rc
    rc -->|"TLS 1.3"| pc
  end

  gen["UPGen and proteus check<br/>offline"]
  adm["Administrator's browser"]

  subgraph srv["Server computer"]
    ps["Proteus server<br/>data port 8443"]
    gw["Gateway<br/>loopback"]
    cli["Command line"]
    mg["API and dashboard<br/>127.0.0.1:9443"]
    db[("State folder:<br/>database, key")]
    ps -->|"TLS 1.3"| gw
    gw --> db
    cli --> db
    mg --> db
  end

  pc ==>|"generated protocol"| ps
  gen -->|"specification"| cli
  adm -->|"HTTPS"| mg
  gw -->|"TCP 80 or 443"| web["Website"]
```

The TLS 1.3 connection starts in the relay client and ends in the gateway. The two Proteus processes carry it, but they do not hold its keys.

## Processes and listeners

| Where | Process | Listens on | Reachable from |
|---|---|---|---|
| Server | `proteus fixed server` | the address given with `serve --listen`, port from `init --port` (default 127.0.0.1:8443) | clients |
| Server | Python: gateway | 127.0.0.1, random port | the Proteus server process |
| Server | Python: management | 127.0.0.1:9443 (`--admin-port`) | the server itself |
| Client | Python: SOCKS5 proxy | 127.0.0.1:1080 (`--port`) | the client computer |
| Client | `proteus fixed client` | 127.0.0.1, random port | the relay client |

Gateway and management share one Python process. The Proteus server process has one fixed target, the gateway. A peer cannot tell it to connect anywhere else.

## Why it is built this way

* **The transport is not trusted with access.** Everybody who has the protocol specification can reach the gateway's TLS port. Only a valid device token gets further. Losing a specification does not give anybody a way out through the server.
* **Identity and content protection come from TLS 1.3**, not from the generated protocol. The research code around the outer protocol has not been audited, so the relay does not depend on it for secrecy.
* **Python and Rust are separate processes.** The Python program starts the Proteus program and holds its standard input open. If the Python program ends, the Proteus program ends too.
* **One server, one database file.** SQLite keeps the installation simple. The list of other servers in the dashboard is an address book and does not control them.

## Trust boundaries

| Boundary | What crosses it | Protection |
|---|---|---|
| Application to relay client | SOCKS5 with a password, in clear text | loopback only |
| Client computer to server | generated protocol | TLS 1.3 inside it: server certificate from the profile, device token |
| Gateway to website | the application's own traffic | the application's own HTTPS, if it uses HTTPS |
| Administrator to management | HTTPS | password, role, extra header for changes, loopback only |
| Administrator to user | profile file and unlock code | AES-256 file; the code has to travel a different way |

Trusted without further checks: the operating systems, the administrator, the server's name resolver, the clock and the computer that built the programs. See [security and limitations](SECURITY_AND_LIMITATIONS.md).

## Life of a client session

| Event | What happens |
|---|---|
| Import | The profile file is decrypted once as a test, checked and saved in encrypted form. |
| Connect | The specification is written to a private temporary folder, checked by `proteus check` and read by the Proteus client. Then the file is deleted. The client checks the server's certificate and sends a test request with the device token. Only then does it open the SOCKS5 port. |
| Connected | Each application connection gets its own transport and its own TLS connection. The desktop window repeats the test request every 20 seconds. |
| Test request fails | The window shows an error and closes the SOCKS5 port. Applications then get a connection error. They are not sent around the relay by this program. |
| Disconnect | Open connections are closed at once, the Proteus process stops, the temporary folder is removed. |
| Device revoked or expired | New connections are refused at once, open ones end within about a second. |
| Server restarts | The next connection works again without a new profile, as long as the active specification is the same. |

## Limits

One server accepts 64 transports and 48 sessions, with 8 sessions per user. These and all other limits are constants in the source code. They are listed in the [configuration reference](CONFIGURATION.md#fixed-limits).
