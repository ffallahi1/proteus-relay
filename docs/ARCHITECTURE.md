# Architecture and lifecycle

```mermaid
flowchart TD
  App["Configured TCP application"] --> Local["Loopback SOCKS5 client"]
  Local --> Client["Proteus client interpreter"]
  Client --> Server["Proteus server interpreter"]
  Server --> Gateway["TLS gateway and access checks"]
  Gateway --> Origin["Approved destination"]
  Gateway --> DB[("SQLite")]
  Admin["Loopback HTTPS dashboard"] --> DB
  Gen["Offline UPGen and checker"] --> DB
```

One Python service supervises a Rust sidecar and runs two distinct listeners. The externally reachable data listener, when explicitly configured, belongs to Proteus. The sidecar's **only** outgoing peer is the local TLS gateway. A peer with a PSF can reach the TLS handshake. Only a valid device can request a destination. Management uses a different loopback HTTPS port and separate administrator or observer credentials.

At the desktop, each SOCKS CONNECT opens a TLS 1.3 session over its own fixed-peer Proteus connection. The peer certificate comes from a trusted, encrypted profile. The client supplies the version, PSF digest and a random device token inside TLS. DNS resolution of SOCKS domain requests happens at the server. The gateway validates every returned IP before it dials any of them, then dials an approved numeric address directly. Separate connections and per-device authorizations isolate sessions. No cross-user multiplexing or transparent application replay occurs.

## Desktop state transitions

| State or event | Behavior visible to the user |
|---|---|
| Initial setup | Import an encrypted profile, enter the separate unlock code and select its server. |
| Connect | Validate size and format, run the official PSF checker, start the child on an OS-selected loopback port, delete the decrypted PSF once the child is ready, verify the TLS peer and send an authenticated probe. |
| Connected | Expose the application listener only after the probe succeeds. Show the port, local credentials and byte counters. |
| Refused or incompatible | An unsupported profile version fails import/unlock. A mismatched running PSF fails transport or the digest check. A certificate mismatch fails TLS. Expired or revoked devices receive an access error. |
| Lost connection | Each open stream closes or returns an error. A new stream creates a fresh transport. The desktop probes every 20 seconds while connected. A failed probe moves the UI to an error and shuts down the local listener. |
| Disconnect | Close the listener, cancel active stream tasks, stop the sidecar and remove the temporary folder. The user can reconnect manually. |
| Remove profile | Delete the saved encrypted copy. An administrator separately controls server-side revocation. |
| Updated server/client | Version 1 peers require an exact wire-version match. Operators distribute new encrypted profiles for changed endpoints, trust anchors or PSFs. |

Local SOCKS credentials are distinct from device credentials. A user choosing the single-user setting explicitly allows other local processes to use the loopback proxy. The original import file remains wherever its owner saved it.

## Internal wire contract v1

All fields below travel inside TLS. The admission request contains one version octet, the 32-byte PSF SHA-256, the 32-byte device token, and one operation octet. `P` probes readiness. `C` adds a SOCKS5 address and big-endian port. The gateway returns one reply octet using the supported SOCKS reply values. Successful CONNECT enters a bidirectional data phase. Each frame has a two-byte big-endian length followed by up to 16,384 bytes. A zero length closes only the sender's write direction, preserving TCP half-close through TLS. A truncated or oversize frame ends the stream. Changes to this contract must increment the wire version and include rejection tests.
