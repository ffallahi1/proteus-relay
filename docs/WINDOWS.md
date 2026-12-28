# Windows client

There is a client for Windows, but no server. The server needs [Linux](LINUX.md).

## What was tested

The package of v0.1.3 passed 39 checks on **one** computer with Windows 11 Home (26H2, x64), with a standard user account and with Defender and Smart App Control switched on. Server and client ran on that same computer.

v0.1.4 has the same window and starter, but a newer Python runtime and a new `proteus.exe`. It was tested with Wine on Linux, which does not replace a test on Windows. The [release notes](../../../releases/tag/v0.1.4) say whether the test on Windows 11 has been repeated.

Not tested: a ZIP file downloaded with a browser, a real sign-out, sleep, a change of network, screen readers, Windows 10, Windows on Arm, and a server on another computer. Details: [verification](VERIFICATION.md#windows-11).

## Install

1. Download `proteus-relay-windows-x64-0.1.4.zip` and `SHA256SUMS.txt` from the [release page](../../../releases/tag/v0.1.4).
2. [Compare the checksum.](INSTALLATION.md#verify-the-download)
3. Right-click the ZIP file, choose **Extract All…** and select a folder of your own, for example `Documents\ProteusRelay`.
4. Open `ProteusRelay.exe` in the extracted folder.

Nothing is installed, and administrator rights are not needed. The package contains Python and everything else it needs.

**Windows warns about the program or blocks it?** The program is not signed, so Windows does not know who made it. The warning is correct: Windows cannot check the origin for you. Continue only if the checksum matches and you trust the source. If Smart App Control blocks the program, do not switch that protection off for this prototype.

## Use

![Windows client after transfers, connected](assets/screenshots/windows-client.png)

1. Get two things from the administrator of the server: a profile file (`.upclient`) and, in a different way, its unlock code.
2. Choose **Import profile…**, select the file and enter the code.
3. Choose **Connect** and enter the code again. **Connected** appears after the server has accepted the device.
4. Choose **Proxy details** and enter address, port, user name and password in your application. Switch on DNS through the proxy.

Windows contains `curl.exe`, which is good for a first test. In PowerShell:

```powershell
curl.exe --socks5-hostname 127.0.0.1:1080 --proxy-user relay https://example.com/
```

Write `curl.exe`, not `curl`: in Windows PowerShell, `curl` is a different command. Which programs work with the relay is described in [SOCKS5, HTTP and HTTPS](PROXY_BEHAVIOR.md).

**Disconnect** ends all connections of the relay. Applications then get an error until you connect again or change their proxy setting. The program never changes the proxy settings of Windows.

## Where the program keeps files

| File | Place | Removed |
|---|---|---|
| Saved profiles, encrypted | `%LOCALAPPDATA%\ProteusRelay\profiles` | with **Remove profile** |
| Specification, decrypted | a private temporary folder, for a moment during Connect | as soon as Proteus has read it |

Only you, the administrators of the computer and Windows itself can read these folders. The unlock code is never saved.

## Known limits

* **Speed.** Through the window the test computer reached 1.1 MiB/s for downloads and 1.7 MiB/s for uploads. The window handles network data in steps of 20 ms. The same client code without a window reached about 24 MiB/s.
* **Sharpness.** With display scaling above 100 % the text looks slightly soft.
* **No updates.** The program does not look for new versions.

## Reach a server on another computer

Use one of the two ways in the [Linux guide](LINUX.md#allow-a-client-on-another-computer): a private network, or an SSH tunnel. Windows 11 contains the `ssh` program:

```powershell
ssh -N -L 8443:127.0.0.1:8443 YOU@SERVER
```

Leave that window open and connect the client with a profile for `127.0.0.1:8443`. The tunnel was tested with the Linux client, not with the Windows client.

## Remove

Choose **Remove profile** for each profile, close the program and delete the extracted folder and the profile file you imported from. Tell the administrator to revoke the device if you do not need it any more.

## How the package was made

It was not built on Windows. The parts and their origin are listed in [development](DEVELOPMENT.md#the-windows-package).
