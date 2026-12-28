# Client and server communication

What happens when an application opens one connection through the relay.

## One connection, step by step

```mermaid
sequenceDiagram
  autonumber
  participant A as Application
  participant C as Relay client
  participant PC as Proteus client
  participant PS as Proteus server
  participant G as Gateway
  participant W as Website
  A->>C: user name, password
  C-->>A: accepted
  A->>C: CONNECT example.com 443
  C->>PC: local connection
  PC->>PS: generated protocol, 8443
  PS->>G: local connection
  Note over C,G: From here on: TLS 1.3 from relay client to gateway, carried by Proteus
  C->>G: TLS handshake
  G-->>C: certificate
  Note over C: compares it with<br/>the profile
  C->>G: version, specification digest, device token, CONNECT example.com 443
  Note over G: checks token, limits<br/>and all addresses
  G->>W: TCP connection
  G-->>C: result 0
  C-->>A: success
  A->>W: application data in both directions, for example HTTPS
```

Every application connection gets its own Proteus connection and its own TLS connection. Nothing is shared between connections or users.

## Three layers

| Layer | Between | Task |
|---|---|---|
| Generated protocol | Proteus client and Proteus server | Gives the traffic the message format of the active specification. The relay does not rely on it for secrecy. |
| TLS 1.3 | Relay client and gateway | Proves the identity of the server, encrypts and protects request, token and data |
| Application protocol | Application and website | For example HTTPS, which the relay cannot read |

## The request

All numbers are big-endian. Everything here travels inside TLS.

| Part | Bytes | Content |
|---|---|---|
| Version | 1 | `1` |
| Specification | 32 | SHA-256 of the active specification |
| Device token | 32 | random secret from the profile |
| Operation | 1 | `P` = test request, `C` = connect |
| Address and port | 7 to 259 | only for `C`, in the format of SOCKS5 |

The gateway answers with one byte:

| Code | Meaning | Typical reason |
|---|---|---|
| 0 | Accepted | |
| 1 | Wrong version or specification | The server has changed its specification |
| 2 | Refused | Token unknown, expired or revoked; limit reached; destination not allowed |
| 4 | Not reachable | Name unknown, or the website does not answer |
| 7 | Operation not supported | |
| 8 | Address not supported | |

The relay client passes the code on to the application as the SOCKS5 reply.

## The data

After code 0, both sides send records: two bytes with the length, then up to 16,384 bytes of data. A record of length 0 means "I have no more data to send". The other direction stays open, as in TCP. A longer or incomplete record ends the connection.

## Ending a connection

| Reason | What happens |
|---|---|
| Both sides are finished | The gateway keeps the connection open for up to 30 seconds, so that the last data arrives. A receiver that needs longer loses the rest (F-10). |
| No data for about two minutes | The connection is closed. |
| Device revoked or expired | The gateway checks every second and ends the connection. |
| Database not readable | No new connections; open ones are ended. |
| One hour since the start | The transport ends the connection. |

## Compatibility

The version number is 1 in all releases from 0.1.0 to 0.1.4, and they work together in both directions. A change of this format needs a new number. Both sides also need the same specification, byte for byte. If it differs, the connection fails.

All limits and time limits: [configuration](CONFIGURATION.md#fixed-limits). Code: `relay/client.py`, `relay/network.py`, `protocol/fixed.rs`.
