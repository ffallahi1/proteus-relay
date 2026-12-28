# Troubleshooting

Look for the message or the symptom. The messages are those of v0.1.4.

## Installation

| Symptom | Reason | Solution |
|---|---|---|
| `install.sh` stops without a message | `uv` is missing | [Install uv](https://docs.astral.sh/uv/getting-started/installation/), open a new terminal, repeat |
| `Permission denied` for `run`, `bin/proteus` or `ProteusRelay` | The unpacking tool lost the file permissions | `chmod +x run scripts/install.sh bin/proteus packages/ProteusRelay` |
| `bin/proteus: not found` or no wheel in `packages/` | You use a Git clone or GitHub's "Source code" file, which contain no built programs | [Build them](INSTALLATION.md#build-from-a-git-clone), or use the release archive |
| `GLIBC_2.35 not found` | The system is older than Ubuntu 22.04 | Build on this system |
| `No module named 'tkinter'` with `./run desktop` | Tk is missing | `sudo apt install python3-tk`, or open `packages/ProteusRelay` |

## Server

| Message | Reason | Solution |
|---|---|---|
| `'active'` | No specification is active yet | `stage` and `activate` one: [Linux guide](LINUX.md#set-up) |
| `Choose a new state directory` | The folder for `init` exists | Use another name. Do not delete a folder that you still need. |
| `… does not appear to be an IPv4 or IPv6 address` | `--endpoint` or `--listen` is a name | Use the IP address |
| `Proteus failed to start` | The data port is in use, or the address for `--listen` does not belong to this computer | `ss -ltnp` shows who uses the port. Check the address with `ip addr`. |
| `address already in use` with port 9443 | Another server is running | Stop it, or use `--admin-port` |
| `Lab listeners must use loopback` | `--lab-port` together with a network address | Lab mode works on `127.0.0.1` only |
| `unable to open database file` | Wrong folder for `--state`, or no permission | Check path and user |
| `Proteus could not verify this specification` | The file is damaged, or Proteus does not support it | Generate a new one. This is normal for some generated files. |
| `UNIQUE constraint failed: users.name` | The user exists | Use another name |
| `FOREIGN KEY constraint failed` | `issue` with an unknown user number | Use the number that `add-user` printed |
| `File exists` | The profile file exists. `issue` never overwrites. | Use another file name. The device that was just created is revoked automatically. |

## Client

| Symptom | Reason | Solution |
|---|---|---|
| `Profile is damaged, incompatible, or the unlock code is incorrect` | Wrong code, incomplete file, or the file belongs to another code | Copy the code again without spaces. If it is lost, ask for a new profile. |
| `The connection failed. Check that the server is running …` | Server not running or not reachable, or it now uses a different specification | Check server, address, firewall. After a change of the specification you need a new profile. |
| The command-line client ends **without a message** right after the code | The same: the server cannot be reached. The missing message is a known flaw. | As above |
| The command-line client prints a long Python error that ends with `Request refused (2)` | Device revoked or expired. The message is a known flaw. | Ask the administrator |
| `Server identity verification failed` | Clock is wrong, or the server's certificate has expired or changed | Set the clock. If the server is new, you need a new profile. Never switch the check off. |
| `Access was refused` | Device revoked or expired | Ask the administrator |
| `The local port is in use` | Another program uses port 1080 | Choose another **Local port** and set the same port in the application |
| Connected, but a page does not load | Proxy settings of the application, a forbidden port, or a website that is not reachable | Test with curl as in [lab testing](LAB_TESTING.md). The number in brackets at the end of curl's message is one of these [codes](COMMUNICATION.md#the-request). |
| `localhost` pages load without the relay | The application skips the proxy for local addresses | Remove `localhost` from its exceptions. In curl: `--noproxy ""` |
| Transfers through the window are slow | Known: about 1 MiB/s on the Windows test computer | Use the command-line client on Linux |
| The end of a slow transfer is missing | Known: F-10 | [Known limitations](../SECURITY.md#known-limitations) |
| Text of the packaged Linux program looks coarse | It uses the simple fonts of X11 | `./run desktop` uses the normal fonts |

## Windows

| Symptom | Solution |
|---|---|
| Windows warns about the program or blocks it | It is not signed. Read [Windows client](WINDOWS.md#install) before you decide. |
| The program does not start from inside the ZIP file | Extract the whole ZIP file first |
| `curl` in PowerShell does not know the options | Write `curl.exe` |

## Dashboard and API

| Symptom | Reason | Solution |
|---|---|---|
| The browser warns about the certificate | The server made it itself | [Compare the fingerprint](LINUX.md#dashboard), then accept it |
| Not reachable from another computer | Intended. It listens on `127.0.0.1` only. | SSH tunnel for port 9443 |
| 401, 403, 409, 422, 429, 500 | | [Table of answers](API_AND_DASHBOARD.md#api) |
| Password lost | | `./run --state DIR reset-staff admin` |

## Still not solved

Open an [issue](../../../issues) with version, system, the command, the complete message and what you expected. Remove passwords, unlock codes, tokens, profile files, names and addresses first. Security problems do not belong there: see the [security policy](../SECURITY.md#report-a-vulnerability).
