# Demonstration script

A demonstration of about eight minutes on one Linux computer. It uses only local test websites, so it works without Internet and shows nothing private. The result looks like [this recording](../assets/screenshots/demo.gif).

## Before the demonstration

1. [Install the release](../INSTALLATION.md#install-from-the-release-archive) on Ubuntu 24.04.
2. Set up the lab: [terminals 1 and 2](../LAB_TESTING.md#set-up-the-lab). Skip `add-user` and `issue`, because you will show these steps in the dashboard.
3. Open `https://127.0.0.1:9443` in a browser, accept the certificate and sign in as `admin`. The password is in `~/relay-demo/staff.txt`.
4. Open the client: `./run desktop`, or `packages/ProteusRelay`.
5. Open a large, empty terminal for the requests. Make the text big enough for the last row.
6. Try everything once, then remove the test device again.

Close everything that shows passwords, mail or chats. Switch off notifications.

## The demonstration

### 1. What it is (1 minute)

Show the beginning of the [README](../../README.md).

> "This is a relay for single applications. Between client and server it speaks a network protocol that a generator invented: UPGen, a research project. Another research program, Proteus, speaks that protocol. My part is the service around them: access for each device, rules, administration, clients and tests. It is a prototype. One known problem is not solved, so the server must not be on the Internet."

### 2. One picture of the architecture (1 minute)

Show the [diagram](../ARCHITECTURE.md#the-complete-system). Follow one request with the mouse: application, client, Proteus, gateway, website.

> "The generated protocol is the outer layer. Inside it is ordinary TLS 1.3. I do not trust the outer layer with security, because nobody has audited it."

### 3. Issue a profile (1 minute)

In the dashboard, add the user `Demo user` and issue a profile for `Linux laptop`, valid for 7 days. The browser downloads the profile. The page shows the unlock code once.

> "The server stores only a hash of the token inside. If I lose the code, I have to issue a new profile."

A code on the screen is no problem here: this device exists only on your computer and will be revoked in a few minutes. For a recording, hide it.

### 4. Without the relay nothing gets through (30 seconds)

In the free terminal:

```sh
cd ~/relay-demo
via() { curl -sS --noproxy "" --socks5-hostname 127.0.0.1:1080 --proxy-user "relay:$PW" "$@"; }
via http://localhost:8080/index.txt
```

The request fails: nothing listens on port 1080 yet.

> "This application is set to use the relay. While the client is not connected, it gets an error. It is not sent around the relay."

### 5. Connect (1 minute)

In the client: **Import profile…**, choose the downloaded file, enter the code, then **Connect** and the code again. Open **Proxy details** and copy the password. Store it in the terminal without showing it:

```sh
read -rsp 'Proxy password: ' PW; echo
```

### 6. HTTP and HTTPS (1 minute)

```sh
via http://localhost:8080/index.txt
via --cacert site-cert.pem https://localhost:8444/index.txt
```

Both show `This page came through Proteus Relay.` Point at the counters in the client window.

> "With HTTPS, curl checks the certificate of the website itself. The relay cannot read this traffic."

### 7. Rules (30 seconds)

```sh
via http://localhost:22/
```

The answer ends with `(2)`: refused.

> "The server decides which destinations are allowed. In normal operation these are only public addresses on ports 80 and 443. For this test it is only my two test websites."

### 8. Revoke the device (1 minute)

Choose **Revoke** in the dashboard and repeat the first request:

```sh
via http://localhost:8080/index.txt
```

It is refused at once. After at most 20 seconds the client window shows **Connection error**.

### 9. What is not solved (1 minute)

Show [known limitations](../../SECURITY.md#known-limitations) and [not verified](../VERIFICATION.md#not-verified).

> "The laboratory tests pass, except one small known error. They come from the project itself, so this is no independent audit. The open problem F-16: somebody without any access can make the server use too much memory. I know where a solution would have to be, and I have not built it yet."

This part is worth its time. For a technical audience it says more about the work than another function.

## After the demonstration

[Clean up](../LAB_TESTING.md#clean-up). The lab folder contains keys and passwords, even if only for the demonstration.

## With the Windows client

The server needs Linux. Leave it in lab mode on the Linux computer and connect the Windows computer through an [SSH tunnel](../WINDOWS.md#reach-a-server-on-another-computer). Then the port of the server stays closed for the network. In PowerShell:

```powershell
curl.exe --socks5-hostname 127.0.0.1:1080 --proxy-user relay http://localhost:8080/index.txt
```

`localhost` is resolved on the server, so this shows the test website of the Linux computer. **This setup has been tested with the Linux client only.** Try it before you show it.

## Questions that people ask

| Question | Short answer |
|---|---|
| Did you write UPGen and Proteus? | No. They are by Wails, Jansen, Johnson and Sherr. I built the relay around them. |
| Is it a VPN? | No, single applications and TCP only. |
| Does it get around censorship? | It is designed for that, but it has not been tested. The papers studied the protocols, not this relay. |
| Does it make me anonymous? | At both ends, by design: the network sees only the server, and so does the website. The operator of the server sees both. Nobody independent has tested it. |
| Why TLS inside, if the outer protocol encrypts? | The outer protocol is not audited and does not identify users. |
| Why two languages? | Proteus is written in Rust. The service around it is simpler to write and test in Python. |
| What would you do next? | A memory limit inside the transport for F-16, a signed Windows program, tests on more systems, a review by somebody else. |
