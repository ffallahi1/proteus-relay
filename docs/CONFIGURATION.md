# Configuration reference

| Interface | Supported settings and behavior |
|---|---|
| Global CLI | `--state DIR` precedes the command. Default is `relay-state` in the working directory. `--version` prints the application version. Use `--help` for built-in syntax. |
| `init` | `--name` is the displayed server name. `--endpoint` is the numeric IPv4 or IPv6 advertised to desktop clients. `--port` selects the data listener port. Defaults are My relay, 127.0.0.1 and 8443. |
| `stage FILE`, `activate DIGEST` | Accept and check up to 128 KiB of trusted PSF data. A failed check leaves the previous selection intact. Activation takes effect at restart. |
| `add-user NAME`, `issue ID LABEL FILE` | Create a customer and issue a device bundle. `--days` defaults to 30 and supports 1–90. Issuance refuses to overwrite a file and revokes the newly created credential on write failure. |
| `revoke DEVICE`, `reset-staff ROLE` | Revoke a device or reset the password for admin/observer. A cached administrator authentication may last 30 seconds after a password reset. Restart to clear it immediately. |
| `serve` | `--listen` defaults to 127.0.0.1. `--admin-port` defaults to 9443. Repeat `--deny-net CIDR` for infrastructure ranges. Repeating `--lab-port PORT` selects a mutually exclusive local-only egress policy. It accepts localhost, 127.0.0.1 or ::1 on those ports and requires a loopback ingress bind. |
| `client FILE`, `desktop` | CLI prompts for unlock code. Local port defaults to 1080. `--port` changes it and `--single-user` enables local passwordless access. GUI exposes equivalent settings. |
| `backup DIRECTORY`, `restore DIRECTORY` | Backup destination must be fresh. For restore, `--state` names the new destination, and the positional directory names the backup source. Restoring invalidates all device credentials in that copy. |
| `RELAY_PROTEUS` | Optional absolute path to the compatible sidecar. The native installer sets it. Standalone packaged desktop has a built-in copy. Configure this variable only in a trusted process environment. |
| Profile configuration | Wire version, numeric server IP/port, display name, device ID, expiry, SHA-256, PSF, trusted certificate, device token and separate local SOCKS password. The administrator generates these fields. |
| Generator options | `scripts/generate.py OUTPUT [--seed N]`. CPU model and dependency pins live under `protocol/`. The wrapper refuses to overwrite the output. |

The outer Rust listener permits 64 simultaneous transports and limits a transport lifetime to one hour. On the server, a connection must reach the gateway within 10 seconds and is dropped 30 seconds after the gateway closes the session. Gateway caps include 48 admitted sessions, eight per user, and 120 admissions per device per minute (readiness probes are not counted). A finished session is no longer counted; its connection may stay open for up to 30 seconds while the end of the transfer is delivered. The client permits 24 simultaneous local handshakes/streams. The service accepts public TCP ports 80 and 443. Idle data sessions close after roughly two minutes, checked at intervals of up to 15 seconds. The admission timeout is ten seconds, with a three-second budget per numerical egress connection attempt. Local SOCKS setup is limited to 12 seconds. Management rejects excessive uncached login attempts (20 in a rolling minute). These limits are source constants for this release.

Values for lab ports and forbidden networks are runtime arguments. Persist them in the service manager. A database backup does not capture command-line flags, firewall rules or unit overrides.
