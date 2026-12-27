# Privacy and observability

| Observer or store | Information available |
|---|---|
| Local desktop | Selected server, temporary PSF (deleted once the transport has read it), local SOCKS credentials and in-memory traffic counters. Persistent copies of profiles are encrypted. On Windows 11 only the user, administrators and the system had access to the profile folder and the temporary file (checked with 0.1.2). |
| Network between client and server | Both endpoint IPs, TCP ports, timing, volume and connection lifetime. |
| Relay operator | Source addresses at the network layer, device identities during admission, requested destination and resolved IP during forwarding, traffic timing and byte counts. Plain HTTP is readable at egress. |
| Server resolver and destination | Looked-up names reach the configured resolver. The destination sees connections from the server and the application data its endpoint ordinarily receives. |
| SQLite and backups | Users, device labels and expiry, revocation flags, token hashes, PSFs, configuration, staff password verifiers and administrative history. Server private key also resides in the state directory and backup. |

The application's default persistent records do not contain per-destination browsing histories. Aggregate counts reset on restart. The Rust process runs with logging off and its stderr discarded. HTTP access logs on the management listener are disabled. OS firewalls, DNS resolvers, hosting providers, browsers, backups and external monitoring can keep independent records. Configure and review these separately.

For a SOCKS domain request, the client passes the target name to the gateway. If an application resolves the name first and supplies an IP, that lookup has already occurred outside this proxy. HTTP/3 and other UDP flows, WebRTC, operating-system updates and other applications may bypass it entirely. Disconnecting stops the local listener and in-flight streams. There is no device-wide kill switch, browser privacy configuration or anonymity guarantee.
