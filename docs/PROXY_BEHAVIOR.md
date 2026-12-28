# SOCKS5, HTTP and HTTPS

What an application sees when it uses the relay, and which destinations the server allows.

## From the request to the website

The local proxy and the gateway check a request in this order. The server resolves the name between the second and the third question.

```mermaid
flowchart LR
  app["Application:<br/>name and port"] --> pw{"Local proxy:<br/>password<br/>correct?"}
  pw -->|yes| dev{"Gateway:<br/>device valid,<br/>limits kept?"}
  dev -->|yes| dst{"Port 80 or 443,<br/>all addresses<br/>public?"}
  dst -->|yes| web["Connection to<br/>the website"]
  pw -->|no| r1["refused"]
  dev -->|no| r2["refused,<br/>code 2"]
  dst -->|no| r3["refused,<br/>code 2"]
```

## SOCKS5

| Feature | State |
|---|---|
| CONNECT over TCP | Supported |
| Destination as name, IPv4 or IPv6 address | Supported |
| User name and password (RFC 1929) | Required by default. User name `relay`, password from **Proxy details** or from the command line |
| Without password | Only if you switch it on: **Allow all apps on this computer without a password**, or `--single-user` |
| UDP ASSOCIATE, BIND | Refused with code 7 |
| SOCKS4, HTTP proxy | Not supported, the connection is closed |

The proxy listens on `127.0.0.1` only. The client accepts up to 24 connections at the same time.

## Names (DNS)

If the application sends the **name** to the proxy, the server resolves it. No name lookup leaves the client computer for this connection. In curl this is `--socks5-hostname`, in Firefox **Proxy DNS when using SOCKS v5**.

If the application resolves the name itself and sends an **address**, that lookup has already happened on the normal way, outside the relay.

## HTTP and HTTPS

The relay does not look into the traffic. It passes bytes on. What is protected on which part of the way depends on the application:

```mermaid
flowchart LR
  subgraph s1["HTTPS"]
    a2["Application"] -->|"encrypted by the<br/>application"| c2["Relay client"]
    c2 ==>|"encrypted twice"| g2["Relay server"]
    g2 -->|"encrypted by the<br/>application"| w2["Website"]
  end
  subgraph s2["HTTP"]
    a1["Application"] -->|"readable, inside<br/>the computer"| c1["Relay client"]
    c1 ==>|"encrypted by<br/>the relay"| g1["Relay server"]
    g1 -->|"readable"| w1["Website"]
  end
  w2 ~~~ x1[" "] ~~~ x2[" "]
  style x1 fill:none,stroke:none
  style x2 fill:none,stroke:none
```

| | HTTP | HTTPS |
|---|---|---|
| Between client and server | protected by TLS 1.3 of the relay | protected twice |
| At the server | readable for the operator of the server | encrypted; the operator sees name, port, time and amount |
| Between server and website | **not encrypted** | encrypted by the application |
| Certificate of the website | none | checked by the application, as without the relay |

Use HTTPS. The relay does not make HTTP safe behind the server.

HTTP/3 uses UDP and cannot go through the relay.

## Which destinations are allowed

The server resolves a name, checks **all** addresses, and connects to one of the checked addresses without asking the name server again.

| Destination | Result |
|---|---|
| Public address, TCP port 80 or 443 | allowed |
| Any other port | refused |
| Loopback, private, link-local, multicast, reserved and documentation ranges | refused |
| IPv6 ranges that can contain IPv4 addresses, for example 6to4, Teredo and NAT64 | refused |
| The address of the server itself (`init --endpoint`) | refused |
| Ranges given with `serve --deny-net` | refused |
| A name with one allowed and one forbidden address | refused |

Add public addresses that belong to your own infrastructure with `--deny-net`. The server cannot know them. A firewall for outgoing connections is useful as a second barrier.

In [lab mode](LAB_TESTING.md#lab-mode) the rules are the other way round: only the given ports on the server itself are allowed.

## What applications notice

| Situation | Application gets | curl shows |
|---|---|---|
| Client not connected | connection refused at `127.0.0.1:1080` | `(7) Failed to connect` |
| Wrong proxy password | authentication failed | `(97) User was rejected by the SOCKS5 server` |
| No proxy password | no accepted method | `(97) No authentication method was acceptable` |
| Destination not allowed, device revoked, limit reached | code 2 | `(97) Can't complete SOCKS5 connection … (2)` |
| Website not reachable, name unknown | code 4 | `(97) Can't complete SOCKS5 connection … (4)` |

An application may react to an error by connecting directly, without the proxy. The relay cannot prevent that. It is not a barrier for the whole computer. If traffic must never leave without the relay, you need a firewall rule on the client computer, which this project does not provide.
