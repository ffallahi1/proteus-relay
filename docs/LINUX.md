# Linux: server and client

Install the program first: [installation](INSTALLATION.md). All commands run in the folder of the program.

> [!WARNING]
> Keep the server on this computer or on a private network that you control. Do not open its port to the Internet while [F-16](../SECURITY.md#known-limitations) is unresolved.

## Server

### Set up

```sh
./run --state relay-state init --name "My relay"
```

This creates the folder `relay-state` with database, certificate and key, and prints two passwords: one for `admin`, one for the read-only role `observer`. They are shown once. Keep them in a password manager.

The server needs a protocol specification. Generate a private one ([details](UPGEN.md)):

```sh
.venv/bin/python scripts/generate.py private.psf
digest=$(./run --state relay-state stage private.psf)
./run --state relay-state activate "$digest"
```

For a test on one computer you can use a public test specification instead: `tests/fixtures/candidate-702.psf`. Everybody can read these files, so do not use them for anything else.

Add a user and issue a profile for a device:

```sh
./run --state relay-state add-user "First user"
./run --state relay-state issue 1 "Laptop" laptop.upclient --days 30
```

`add-user` prints the number of the user, here `1`. `issue` writes the encrypted profile file and prints the unlock code once. Send file and code to the user in two different ways. The dashboard can do both steps as well.

### Start and stop

```sh
./run --state relay-state serve
```

`Ready: data 8443, management https://127.0.0.1:9443` means that the server is running. Ctrl+C stops it. If you close the terminal, the server stops too. To keep it running, start it as a service, or with `nohup`:

```sh
nohup ./run --state relay-state serve > server.log 2>&1 &
```

### Allow a client on another computer

By default everything stays on this computer. For a client on your **private** network, use the address of the server in that network. This example uses `192.168.50.10`:

```sh
./run --state relay-state init --name "My relay" --endpoint 192.168.50.10
./run --state relay-state serve --listen 192.168.50.10
```

`--endpoint` is the address that goes into the profiles. `--listen` is the address on which the server accepts connections. Both have to be IP addresses, not names. Allow the port only for the computers that need it, in the firewall of the server.

A way without an open port is an SSH tunnel. Leave the server on `127.0.0.1` and run this on the client computer:

```sh
ssh -N -L 8443:127.0.0.1:8443 YOU@SERVER
```

The profile then keeps the default address `127.0.0.1:8443`. This was tested with the Linux client. It also works with a server in [lab mode](LAB_TESTING.md#lab-mode).

### Dashboard

Open `https://127.0.0.1:9443` in a browser on the server and sign in as `admin`. The browser warns about the certificate, because the server made it itself. Before you accept it, compare the fingerprint that the browser shows with this one:

```sh
openssl x509 -in relay-state/server.pem -noout -fingerprint -sha256
```

From another computer, use an SSH tunnel for port 9443 in the same way as above. The management port never listens on the network.

### Run as a system service

The unit `deployment/proteus-relay.service` was tested on Ubuntu 24.04 with v0.1.3 and has not changed since. It runs the server as its own user without special rights, limits memory to 384 MiB and restarts it after a failure.

Start in the folder that contains the unpacked folder `proteus-relay-0.1.4`. Create the account, copy the program and install it. On Ubuntu 24.04 this uses the Python 3.12 of the system. On another system, install Python 3.12 for all users first: a Python that uv downloads into your home folder is not readable for the service.

```sh
sudo useradd --system --home-dir /var/lib/proteus-relay --shell /usr/sbin/nologin proteus-relay
sudo install -d -o proteus-relay -g proteus-relay -m 0700 /var/lib/proteus-relay
sudo cp -r proteus-relay-0.1.4 /opt/proteus-relay
sudo chown -R "$USER" /opt/proteus-relay
cd /opt/proteus-relay
sh scripts/install.sh
.venv/bin/python scripts/generate.py ~/private.psf
sudo chown -R root:root /opt/proteus-relay
```

The generator leaves several gigabytes in `/opt/proteus-relay/build`. Delete that folder afterwards, or generate the specification on another computer.

Set up the server as the new account. The function `relay` saves typing:

```sh
relay() { sudo -u proteus-relay /opt/proteus-relay/run --state /var/lib/proteus-relay/state "$@"; }

sudo install -o proteus-relay -g proteus-relay -m 0600 ~/private.psf /var/lib/proteus-relay/private.psf
relay init --name "My relay"
relay activate "$(relay stage /var/lib/proteus-relay/private.psf)"
relay add-user "First user"
relay issue 1 "Laptop" /var/lib/proteus-relay/laptop.upclient --days 30
sudo install -o "$USER" -m 0600 /var/lib/proteus-relay/laptop.upclient ~/laptop.upclient
sudo rm /var/lib/proteus-relay/laptop.upclient /var/lib/proteus-relay/private.psf
```

Install and start the unit:

```sh
sudo cp /opt/proteus-relay/deployment/proteus-relay.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now proteus-relay.service
systemctl status proteus-relay.service
```

The unit listens on `127.0.0.1`. For a private network, change the `ExecStart` line with `sudo systemctl edit --full proteus-relay.service` and restart the service.

### Docker

`deployment/Dockerfile` and `deployment/compose.yaml` are included, but **nobody has tested them**. They need the built files from the release archive.

## Client

### Desktop window

Open `packages/ProteusRelay` from the release archive. It needs no installation. In a clone, use `./run desktop`.

![Linux client, connected](assets/screenshots/linux-client.png)

1. **Import profile…**: select the `.upclient` file and enter the unlock code. The program stores the file in encrypted form in `~/.local/share/ProteusRelay/profiles`. It does not store the code.
2. **Connect**: enter the code again. **Connected** appears after the server has accepted the device.
3. **Proxy details**: shows address, user name and password for your applications.

The picture shows `./run desktop`. The single-file program has the same functions, but [looks plainer](assets/screenshots/linux-client-packaged.png), because it draws text with the simple fonts of X11.

### Command line

```sh
./run client laptop.upclient --port 1080
```

The program asks for the unlock code and prints the address and the password of the local proxy. Ctrl+C disconnects.

### Set up an application

| Setting | Value |
|---|---|
| Proxy type | SOCKS5 |
| Address and port | `127.0.0.1`, `1080` |
| User name | `relay` |
| Password | from **Proxy details** |
| DNS through the proxy | on |

curl, for example:

```sh
curl --socks5-hostname 127.0.0.1:1080 --proxy-user relay https://example.com/
```

The settings of Firefox and Chrome have no field for the password of a SOCKS5 proxy. For them, disconnect, select **Allow all apps on this computer without a password** and connect again. From then on every program and every user on this computer can use the relay, so do this only on a computer that you use alone. What applications can and cannot do through the relay is described in [SOCKS5, HTTP and HTTPS](PROXY_BEHAVIOR.md).
