# Manual lab testing

This guide builds a small lab on one Linux computer and checks the main functions by hand. Everything runs on `127.0.0.1`. Nothing is reachable from the network, and no other computer is contacted.

Test only systems that you own. Do not try to reproduce F-16 or a connection flood outside an isolated lab. This guide does not contain such tests.

## Lab mode

In normal operation the server connects only to public addresses on ports 80 and 443. A test website on the same computer would be refused. For tests there is a lab mode:

```text
./run … serve --lab-port 8080 --lab-port 8444
```

Now the opposite is true: **only** the given ports on the server itself are allowed (`localhost`, `127.0.0.1`, `::1`), and nothing else. Lab mode works only while the server listens on a loopback address. The dashboard shows **Local test**.

## Set up the lab

You need the [installed release](INSTALLATION.md#install-from-the-release-archive), four terminals, and `curl`, `openssl` and `python3`.

**Terminal 1: two test websites**, HTTP on port 8080 and HTTPS on port 8444:

```sh
mkdir -p ~/relay-demo/site
cd ~/relay-demo
printf 'This page came through Proteus Relay.\n' > site/index.txt
head -c 20000000 /dev/urandom > site/big.bin
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 7 \
  -keyout site-key.pem -out site-cert.pem \
  -subj /CN=localhost -addext subjectAltName=DNS:localhost
python3 -m http.server 8080 --bind 127.0.0.1 --directory site &
cd site
openssl s_server -accept 127.0.0.1:8444 -cert ../site-cert.pem -key ../site-key.pem -WWW
```

**Terminal 2: the server**, in the folder `proteus-relay-0.1.4`:

```sh
./run --state ~/relay-demo/state init --name "Demo relay" > ~/relay-demo/staff.txt
digest=$(./run --state ~/relay-demo/state stage tests/fixtures/candidate-702.psf)
./run --state ~/relay-demo/state activate "$digest"
./run --state ~/relay-demo/state add-user "Demo user"
./run --state ~/relay-demo/state issue 1 "Linux laptop" ~/relay-demo/laptop.upclient --days 7
./run --state ~/relay-demo/state serve --lab-port 8080 --lab-port 8444
```

The passwords of `admin` and `observer` are in `~/relay-demo/staff.txt`. The command `issue` prints the unlock code. The last line must be `Ready: data 8443, management https://127.0.0.1:9443`.

![Server started in lab mode](assets/screenshots/server-start.png)

**Terminal 3: the client**, in the same folder:

```sh
./run client ~/relay-demo/laptop.upclient
```

Enter the unlock code. The client prints the address and the password of the local proxy. You can use the [desktop window](LINUX.md#desktop-window) instead.

**Terminal 4: requests.** The function `via` sends a request through the relay. `read` asks for the proxy password without showing it.

```sh
cd ~/relay-demo
read -rsp 'Proxy password: ' PW; echo
via() { curl -sS --noproxy "" --socks5-hostname 127.0.0.1:1080 --proxy-user "relay:$PW" "$@"; }
```

`--noproxy ""` is important: many systems skip the proxy for `localhost`.

## Tests

Tests 1 to 9 use terminal 4.

### 1. HTTP

```sh
via http://localhost:8080/index.txt
```

Expected: `This page came through Proteus Relay.`

### 2. HTTPS with certificate check

```sh
via --cacert site-cert.pem https://localhost:8444/index.txt
via https://localhost:8444/index.txt
```

Expected: the first request shows the page. The second fails with curl error 60, because curl does not know the certificate. So curl talks to the website itself, and the relay does not intercept the connection.

![Requests through the relay](assets/screenshots/requests.png)

### 3. Content arrives unchanged

```sh
via http://localhost:8080/big.bin | sha256sum
sha256sum < site/big.bin
```

Expected: the same checksum twice.

### 4. Several connections at once

```sh
for i in 1 2 3 4 5 6 7 8; do via http://localhost:8080/big.bin | sha256sum & done; wait
```

Expected: the same checksum eight times.

### 5. A forbidden destination

```sh
via http://localhost:22/
via http://example.com/
```

Expected: both fail with `Can't complete SOCKS5 connection … (2)`. Code 2 means "refused".

### 6. The local proxy needs its password

```sh
curl -sS --noproxy "" --socks5-hostname 127.0.0.1:1080 --proxy-user relay:wrong http://localhost:8080/index.txt
curl -sS --noproxy "" --socks5-hostname 127.0.0.1:1080 http://localhost:8080/index.txt
```

Expected: `User was rejected by the SOCKS5 server` and `No authentication method was acceptable`.

### 7. Nothing listens on the network

```sh
ss -ltnH | awk '{print $4}' | grep -E ':(1080|8443|9443)$'
```

Expected: three lines, all with `127.0.0.1`.

### 8. API and roles

```sh
curl -sS --cacert state/server.pem --user observer https://127.0.0.1:9443/api/status
curl -sS --cacert state/server.pem --user observer -H 'X-Relay-Action: 1' \
  -H 'Content-Type: application/json' --data '{"name":"x"}' https://127.0.0.1:9443/api/users
```

curl asks for the password of `observer`. Expected: the first request shows the status with `"version":"0.1.4"` and `"lab":true`. The second is refused with `Administrator action required`.

### 9. Traffic is not readable between client and server

This needs `tcpdump` and administrator rights. Record the data port while you send one request in another terminal, then stop the recording with Ctrl+C.

```sh
sudo tcpdump -i lo -w relay.pcap port 8443
```

```sh
grep -c 'This page came through' relay.pcap
```

Expected: `0`. For comparison, record port 8080 in the same way: there the text is readable, because that is the plain HTTP connection between server and website.

### 10. Dashboard

Open `https://127.0.0.1:9443`, sign in as `admin` and issue a profile for a second device. Expected: the browser downloads a `.upclient` file, the page shows an unlock code once, and the device appears in the table. Reload the page: the code is gone.

### 11. Revocation ends an open connection

Start a long download in terminal 4:

```sh
head -c 200000000 /dev/zero > site/long.bin
via --limit-rate 5M -o /dev/null http://localhost:8080/long.bin
```

While it runs, revoke the device in a fifth terminal, in the folder of the program:

```sh
./run --state ~/relay-demo/state revoke 1
```

Expected: the download breaks off within a few seconds with curl error 18, "transfer closed". The server ends the connection within about a second. curl first reads the data that has already arrived on its computer. Every new request fails with code 2.

The desktop window shows **Connection error** after at most 20 seconds. The command-line client stays open and does not show this.

### 12. The client stops, applications do not go around it

Stop the client with Ctrl+C in terminal 3 and repeat test 1.

Expected: `Failed to connect to 127.0.0.1 port 1080`. The page does not appear.

### 13. Backup and restore

```sh
./run --state ~/relay-demo/state backup ~/relay-demo/backup
./run --state ~/relay-demo/restored restore ~/relay-demo/backup
python3 -c "import sqlite3,os;print(sqlite3.connect(os.path.expanduser('~/relay-demo/restored/relay.sqlite3')).execute('SELECT id,revoked FROM devices').fetchall())"
```

Expected: every device in the restored copy has the value `1` for "revoked".

### 14. A damaged specification is refused

```sh
head -c 200 tests/fixtures/candidate-702.psf > ~/relay-demo/broken.psf
./run --state ~/relay-demo/state stage ~/relay-demo/broken.psf
```

Expected: `Proteus could not verify this specification`. The stored specifications do not change.

## With a second computer

To test a client on another computer without opening a port, use an SSH tunnel. On the client computer:

```sh
ssh -N -L 8443:127.0.0.1:8443 YOU@SERVER
```

The profile from this lab contains the address `127.0.0.1:8443`, so it fits. The test websites are still those on the server: `http://localhost:8080` is resolved there. This works for the [Windows client](WINDOWS.md#reach-a-server-on-another-computer) in the same way, but has been tested with the Linux client only.

## Clean up

Stop all programs with Ctrl+C. Stop the first website with `kill %1` in terminal 1. Then delete the lab, which also deletes the keys and passwords in it:

```sh
rm -r ~/relay-demo
```

In the desktop window, choose **Remove profile**.

## Automated tests

The automated tests of the project cover more cases: [development](DEVELOPMENT.md#tests).

## Record results

Note version, system, command, result, date. Write **blocked**, not "passed", if something could not be tested. Remove passwords, unlock codes, tokens and user names before you share a result.
