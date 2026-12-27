# Development guide

The first-party service is Python with one small Rust integration. Start with `scripts/baseline.py` to see transport-only verification, then follow `relay/client.py`, `relay/network.py` and `relay/sidecar.py` to trace one authenticated stream. The Rust interpreter and generator snapshots are in `vendor/`. The complete archive listing is in `docs/TREE.txt`. The portable Windows bundle can be reproduced separately with [the Windows build guide](WINDOWS_BUILD.md).

| Path | Responsibility |
|---|---|
| relay/client.py, network.py, sidecar.py | SOCKS listener, TLS admission, record framing and actual transport lifecycle |
| relay/store.py, profile.py | SQLite schema/migration, access grants, certificate creation and protected device files |
| relay/cli.py, management.py | Service supervision, local operator commands, roles and HTTPS API |
| relay/desktop.py, dashboard.* | Desktop application and same-origin administration interface |
| protocol/ | Exact upstream pins, build patches, fixed-peer Rust code and administrative generator lock |
| scripts/ | Linux install, local demo, builds, dependency inventory, GUI checks and repeatable benchmark |
| tests/, evidence/ | Security and integration checks, exact public fixtures and recorded execution output |
| deployment/, .github/workflows/ | Native service, optional Compose configuration, quality and manual build workflows |
| bin/, packages/ | Linux sidecar, standalone Linux desktop and platform-independent server wheel |
| licenses/ | Source licenses, Cargo/Python inventory and collected third-party notices |

**Decisions.** SQLite with a transactionally applied schema v2 keeps the initial single-node operations simple. Each operation opens a bounded-time connection; authorizations fail closed on storage errors. A PostgreSQL port would need migration, concurrency and service-outage tests of its own. A separate instance runs for each server. The registry records additional nodes and the desktop selects among profiles. Cross-node device issuance, revocation and orchestration are future work.

The first schema is the SQL literal in `relay/store.py`. The v1→v2 migration runs inside `BEGIN IMMEDIATE`, rechecks the version after acquiring the lock and adds the node inventory. Unknown schema versions are rejected. Appending a migration requires preserving authorization/expiry fields and validating restore behavior on an older snapshot.

**Build.** Use `scripts/build_transport.py` to copy rather than edit the vendor snapshot, apply the dispatch and lock changes, compile with Cargo's locked dependency graph, then install the binary atomically. Run `python -m build --wheel --outdir packages` for the Python wheel and `python scripts/build_desktop.py` on the target OS for the desktop. The UPGen wrapper uses a fresh working copy with its Python 3.12 dependency pins. Each candidate must pass the actual interpreter check. Application and transport dependencies are version-pinned. Bit-for-bit reproducibility across toolchains and image versions was not demonstrated.

**Extensions.** Add any new destination normalization to the server-side resolver and policy together. Keep numerical connections pinned to the vetted answer. A new frame operation requires a wire-version decision and both compatibility and negative tests. Keep audit records free of credentials and browsing destinations. Do not add retries that replay an application stream.

**CI.** Quality jobs run Linux checks and the strict Clippy gate. A separate workflow is started manually to build Linux and Windows artifacts; it has read-only repository permissions and uploads for review. No workflow publishes releases or deploys. Hosted CI and Windows jobs were not executed in this workspace. Review the vendor licenses and collected notices before external redistribution, including the bundled native libraries and frozen runtime.
