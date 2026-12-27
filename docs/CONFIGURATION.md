# Configuration reference

There is no configuration file. The settings are options of the commands, and the rest is in the database of the state folder. `./run --help` and `./run COMMAND --help` show the options.

## Commands

`--state DIR` comes **before** the command. The default is `relay-state` in the current folder.

| Command | Options and default | Effect |
|---|---|---|
| `init` | `--name` "My relay", `--endpoint` 127.0.0.1, `--port` 8443 | Creates a new state folder, prints both passwords. Refuses an existing folder. `--endpoint` must be an IP address. It goes into the profiles. |
| `stage FILE` | | Checks a specification (at most 128 KiB), stores it, prints its SHA-256 |
| `activate SHA256` | | Selects a stored specification for the next start |
| `add-user NAME` | | Prints the number of the user |
| `issue USER LABEL FILE` | `--days` 30 (1 to 90) | Creates a device, writes the profile file, prints the unlock code. Never overwrites a file. |
| `revoke DEVICE` | | Ends the access of a device |
| `reset-staff ROLE` | `admin` or `observer` | Prints a new password |
| `serve` | `--listen` 127.0.0.1, `--admin-port` 9443, `--deny-net NETWORK`, `--lab-port PORT` | Runs the server. The last two options can be repeated. |
| `backup DIR` | | Copies database, certificate and key into a new folder. The server may be running. |
| `restore DIR` | | Creates the folder given with `--state` from a backup and disables all devices in it |
| `client FILE` | `--port` 1080, `--single-user` | Runs the client in the terminal |
| `desktop` | | Opens the desktop window |

`--lab-port` switches to [lab mode](LAB_TESTING.md#lab-mode). It only works together with a loopback address for `--listen`.

Options of `serve` are not stored. For a service they belong into the systemd unit. A backup does not contain them.

## Environment variable

| Variable | Effect |
|---|---|
| `RELAY_PROTEUS` | Path of the Proteus program. `./run` sets it to `bin/proteus`. |

## Ports

| Port | Used by | Change with |
|---|---|---|
| 8443 | data port of the server | `init --port` |
| 9443 | dashboard and API, loopback only | `serve --admin-port` |
| 1080 | SOCKS5 proxy of the client, loopback only | `client --port`, or the field **Local port** |

## Fixed limits

These values are constants in the source code of this release.

| Limit | Value | Where |
|---|---|---|
| Transport connections at the same time | 64 | `protocol/fixed.rs` |
| Time to reach the gateway | 10 s | `protocol/fixed.rs` |
| Time to take the last data after the end | 30 s | `protocol/fixed.rs`, `relay/network.py` |
| Longest life of a connection | 1 hour | `protocol/fixed.rs` |
| Sessions at the same time, all users | 48 | `relay/network.py` |
| Sessions at the same time, one user | 8 | `relay/network.py` |
| New sessions of one device per minute | 120 | `relay/network.py` |
| Idle connection | about 120 s | `relay/network.py` |
| Time for one connection attempt to a website | 3 s per address | `relay/network.py` |
| Connections at the same time, one client | 24 | `relay/client.py` |
| Time for the SOCKS5 request | 12 s | `relay/client.py` |
| Specification | 128 KiB | `relay/profile.py` |
| Validity of a device | 1 to 90 days | `relay/cli.py`, `relay/management.py` |
| Validity of the server certificate | 365 days | `relay/store.py` |
| Sign-in attempts per minute | 20 | `relay/management.py` |

A finished session is no longer counted in the limit of eight, but it can stay open for up to 30 seconds while its last data is delivered.

## Limits of the systemd unit

`deployment/proteus-relay.service` adds: 384 MiB of memory, 64 tasks, 1024 open files, no access to home folders, a read-only system and no special rights. The values are examples. Measure your own load.
