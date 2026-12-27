# Installation

Choose one way:

| You want to | Use |
|---|---|
| Try everything on one Linux computer | [Release archive](#install-from-the-release-archive), then the [quick start](../README.md#quick-start-on-one-linux-computer) |
| Run a server on Linux | [Release archive](#install-from-the-release-archive), then [Linux](LINUX.md) |
| Use the client on Windows 11 | [Windows](WINDOWS.md) |
| Read, change or test the code | [Git clone](#build-from-a-git-clone) |

The green **Code** button and the "Source code" files that GitHub adds to a release contain no built programs. Use `proteus-relay-0.1.3.zip` if you do not want to build anything.

## Requirements

| Part | Needs |
|---|---|
| Server, command-line client | Linux x86-64 with glibc 2.34 or newer, Python 3.12, [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python 3.12 if it is missing. |
| Built desktop program for Linux | Linux x86-64 with glibc 2.35 or newer, X11 or XWayland |
| Windows client | Windows 11 x64 |
| Build from source | additionally Git, a C compiler and Rust with [rustup](https://rustup.rs/). rustup selects Rust 1.97 by itself. |

Everything was tested on Ubuntu 24.04 and on one Windows 11 computer. Other systems may work, but nobody has checked.

## Verify the download

Compare the SHA-256 checksum of the downloaded file with `SHA256SUMS.txt` from the release page:

```text
0bf0bac08a45eb308451aeef331747af9e9947996e37be96170c2eda7c439b0d  proteus-relay-0.1.3.zip
9965f949f5cc91ff3acab4506cfeab19938061902b25f74887f340a74ac45b00  proteus-relay-windows-x64-0.1.3.zip
```

Linux, in the folder with the downloaded files:

```sh
sha256sum --check --ignore-missing SHA256SUMS.txt
```

Each file you have must be reported as `OK`.

Windows PowerShell:

```powershell
Get-FileHash .\proteus-relay-windows-x64-0.1.3.zip -Algorithm SHA256
```

The value after `SHA256` must be the one above. Upper and lower case do not matter.

A matching checksum proves that you have the file that was published. It does not prove who made it, because the files are not signed.

## Install from the release archive

```sh
unzip proteus-relay-0.1.3.zip
cd proteus-relay-0.1.3
sh scripts/install.sh
```

The script creates `.venv`, installs the pinned Python packages after checking their hashes, and prints two versions at the end: `proteus 0.3.0` and `0.1.3`.

From then on `./run` starts the program: `./run --help`. To try it, use `.venv/bin/python scripts/demo.py`. To run a server, continue with [Linux](LINUX.md).

Did your unpacking tool lose the file permissions? Then run this first:

```sh
chmod +x run scripts/install.sh bin/proteus packages/ProteusRelay
```

## Build from a Git clone

A clone contains the source only. Build the transport and the Python package first, then install.

```sh
git clone REPOSITORY_URL proteus-relay    # copy the address from the green "Code" button
cd proteus-relay
python3 scripts/build_transport.py
uv build --wheel --out-dir packages
sh scripts/install.sh
```

The first build of the transport takes a few minutes. It downloads Rust packages, applies the patches from `protocol/` to a temporary copy of Proteus, and puts the program into `bin/`.

Start the graphical client with `./run desktop`. If Python reports that `tkinter` is missing, install Tk with `sudo apt install python3-tk`. The single-file program `packages/ProteusRelay` can be built with `scripts/build_desktop.py`; see [development](DEVELOPMENT.md#build-the-programs).

## Upgrade

Clients and servers of the versions 0.1.0 to 0.1.3 work together. Use 0.1.3 on both sides, because older versions have known defects.

* **Server:** make a [backup](OPERATIONS.md#backup-and-restore), install the new version in a new folder, stop the old server and start the new one with the same `--state` folder. Going back to the older version with the same folder was tested.
* **Client:** close the program and replace it. Saved profiles stay.

## Uninstall

* **Client:** choose **Remove profile** for every saved profile, close the program, delete its folder. Also delete the profile file you imported from.
* **Server:** stop the program, delete its folder and the state folder. The state folder contains the private key; do not leave copies behind. For a system service, disable it first: `sudo systemctl disable --now proteus-relay.service`.

Nothing is installed outside these folders, except the systemd unit if you added it.
