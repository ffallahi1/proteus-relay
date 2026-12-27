# Engineering security review

This is a first-party source and test review. Severity below reflects potential impact on this service, not a CVSS score.

| Finding | Severity | Change or evidence | Remaining work |
|---|---|---|---|
| A standalone routable upstream server would let a holder of its transport configuration request arbitrary destinations | High for this architecture | The service launches only the fixed-peer adapter. Per-device authentication and address policy occur at the TLS gateway. Unauthorized, expired and revoked device tests passed. | OS egress controls and independent bypass review before external use. |
| The protocol research and its Rust implementation have materially different crypto details | High if relying on outer secrecy | Inside Proteus, the client uses independently authenticated TLS 1.3 before transmitting the token or payload. The wrong identity test fails closed. | Independent review of composition and traffic analysis. |
| Original dependency pins produced advisory findings | Supply-chain | Updated the Tokio/ChaCha20 Rust pins and filelock/setuptools for the offline generator. Shipped runtime scans and the generator rescan are in evidence. | The PyPI tool skips the CPU-local PyTorch build and unpublished UPGen. Assess them separately, including model loading. |
| Restoring an old database could re-enable revoked devices | High | The restore command disables all devices in the restored copy and records the operation. Regression test checks the restored credential fails. | Reprovision and reset staff credentials after recovery. |
| Credential revocation during a stream | High | Recheck live grants each second. A real active stream closed on revocation and on database loss. | Revocation across independent servers is manual. |
| Traffic can bypass the proxy | High where confinement is needed | Application-level scope appears in the GUI and guides. Tests cover domain forwarding, numeric policy and disconnect. | OS-wide leak and full routing tests are outside this implementation. |
| Secret or destination leakage in diagnostics | Medium | Rust logging off; no default destination or web access logging; redacted API inventory. First-party secret scan findings were reviewed against public pins. | Independent crash dump/endpoint telemetry and OS logging review. |
| Resource exhaustion at the unauthenticated interpreter | High for public hosting | Fixed-peer connection cap, gateway limits, deadlines and optional systemd memory/FD/task budgets. | Soak, adversarial availability evaluation and operational incident exercises. |
| Publisher and enrollment trust | High for distribution | Hash-pinned inputs, package manifests and encrypted manual enrollment. | Signed release channel, key management and customer provisioning review. |
| Standalone desktop, Linux packaging and Windows coverage | Medium | Linux source UI, native package and backend exercised. Windows runner recipe included. | Windows 11 native execution, installer signing, ACL checks and accessibility review. |
| Rust lint gate | Engineering | Strict Clippy reports upstream `result_large_err` in generated ASN.1 reader code. No test result or quality gate was overridden. | Resolve with upstream and rerun. [Upstream issue](https://github.com/unblockable/proteus/issues/7). |

No public endpoint was deployed and no active censorship-system tests took place. A clean dependency scan enumerates advisories known to the scanner for the resolved versions. It cannot establish absence of exploitable defects in the application, compiler or deployment.
