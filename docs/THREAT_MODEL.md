# Threat model

| Asset / adversary | Control | Residual exposure |
|---|---|---|
| Application bytes and destination names observed on the client–relay link | TLS inside the generated transport; pinned server identity | Endpoint addresses, sizes, timing and outages remain observable. A malicious relay can inspect egress. |
| Proxy allowance stolen by a person with only the PSF | Separate random device token, expiration, active revocation | The outer unauthenticated parser and TLS handshake can still consume resources. |
| Device file copied from disk | AES-encrypted enrollment, high-entropy unlock code, no saved unlock code | Malware, local administrators, crash dumps, temporary PSFs and unlocked process memory are trusted boundaries. |
| Client routed to a false server | TLS certificate and name validation | An adversary controlling enrollment delivery or the trusted server key can compromise identity. |
| Access to internal services or metadata endpoints | Destination port/address filters; numerical dial after resolution | Owner must configure additional local public infrastructure and unusual translation networks. |
| One user monopolizes the service | Connection limits, bounded framing, acquisition and idle timeouts, a deadline before admission, systemd limits | A sustained flood of new connections can still occupy the transport slots, and an unauthenticated sender with enough bandwidth can drive transport memory to the systemd limit (open issue F-16, no tested protection). Against connection floods, limit simultaneous connections per source in front of a public listener. Finished sessions may stay open for up to 30 seconds outside the limit of eight per user. Upstream interpreter resource usage requires independent load assessment. |
| Administrator browser tricked into changing state | TLS, role checks, custom intent header, no CORS grants, clickjacking protection | Stolen administrator credentials and a compromised operator workstation remain in scope for incident response. |
| Poisoned PSF or model corrupts a runtime | Offline generation, pinned upstream model checksum, bounded check, separate process | A trusted admin can still provision unsafe input; an interpreter check is not a sandbox. |
| Restore rolls back a revocation | Restore into a fresh directory; invalidate all restored devices | Operator must rotate potentially stale staff credentials and review retained private keys. |

## Censorship and traffic analysis

The upstream research evaluates protocol classification under assumptions about passive observers, previously unseen benign encrypted protocols, and trusted distribution. This package adds a particular TCP framing and inner TLS behavior. Handshake sizes, packet timing and usage patterns may differ from the study. Neither that paper nor the loopback tests validate this service against an ISP or national filtering system. DNS interference, endpoint IP blocking, allowlist-only access, active probing, bridge disclosure, timing correlation and traffic analysis across both ends were not evaluated here. Service-owner access to a large customer base changes the research distribution assumptions. [Wails et al., USENIX Security 2025](https://www.usenix.org/conference/usenixsecurity25/presentation/wails).

## Trust boundaries

The administrator, enrollment channels, endpoint operating systems, local OS accounts that can read service state, server DNS resolver, upstream source and build pipeline are trusted for their roles. A user's HTTPS connection to an origin can add protection beyond the relay. The origin still receives the relay's public IP.
