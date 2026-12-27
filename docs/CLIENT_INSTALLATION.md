# Desktop installation

## Linux x86-64

On a Linux desktop (built and tested on Ubuntu 24.04 LTS x86-64; it needs glibc 2.35 or newer), extract the archive to a directory you control, mark `packages/ProteusRelay` executable if your archive tool discarded permissions, and open it. It bundles Python, Tk, the X client libraries and the Rust sidecar, and runs on a graphical desktop without extra packages. The program needs a graphical X11-compatible session and an executable temporary directory. A first-party package signature and distribution-specific installers are outstanding. An administrator should deliver the package and its checksum over a trusted channel.

Request the encrypted `.upclient` file and its separate unlock code from your administrator. The **Import profile** action validates the archive and certificate and saves an encrypted copy. The server selector lists imported profiles. Select one, choose a local port such as 1080, and choose **Connect**. Enter the unlock code. **Connected** means the app completed an authenticated exchange with that server and bound its local listener.

## Configure an application once

Select SOCKS version 5, server `127.0.0.1`, and the local port shown. If supported, enable proxy-side DNS. In the default mode, take the username and password from **Proxy details**. They stay stable for that profile. Applications that only support a passwordless SOCKS proxy can use the explicitly selected single-user mode. All processes and users with loopback access can then use your allowance while connected. Keep the default on a shared workstation.

The proxy supports TCP CONNECT, including target names and IPv4/IPv6 literals. UDP, ICMP, system routing, BIND and transparent DNS interception are outside its scope. A browser may bypass loopback addresses, use its own secure DNS or send WebRTC traffic separately. Check that application's proxy, bypass and DNS settings. The provided curl demo explicitly neutralizes the common localhost exception.

**Disconnect** terminates active streams. The client never changes operating-system proxy settings. An application that automatically retries directly can use the normal network. **Remove profile** deletes the copy managed by the desktop. Delete any original enrollment download separately. For a lost device, ask the operator to revoke it.

## Windows 11 x64

The same Tk client and Rust adapter have a native Windows build recipe. There is no Windows binary in this delivery. On a Windows development workstation, install Python 3.12 x64 with Tk, Git, Rustup with MSVC build tools and the C++ workload. From the source directory use the following PowerShell commands. The native Windows build, keyboard navigation, file ACLs, disconnect behavior and upgrade still require verification.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install --require-hashes -r dev.lock
.\.venv\Scripts\python scripts/build_transport.py
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python scripts/build_desktop.py
.\packages\ProteusRelay.exe
```

The GUI stores encrypted profiles under the operating system's local app-data directory on Windows and under `$XDG_DATA_HOME/ProteusRelay/profiles` on Linux (default `~/.local/share`). The unlock code is prompted each time. The protocol engine needs a temporary plaintext PSF while connected. Normal shutdown removes it. Sudden power loss or a hard kill can leave temporary data on disk.

## Uninstall

Disconnect, remove the saved profiles in the application, close it, and delete the extracted executable. Remove any separate enrollment downloads. Removing the local software leaves the server-side credential active until revoked or expired.
