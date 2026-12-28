# Security and limitations

This page explains what the relay protects, against whom, and where that ends. The list of open problems and the way to report new ones are in the [security policy](../SECURITY.md).

## In short

| Question | Answer |
|---|---|
| Can somebody on the network read the traffic between client and server? | No test could. It is protected by TLS 1.3. The outer protocol has not been examined. |
| Can somebody use the server without a profile? | No test could. |
| Can somebody disturb the server without a profile? | **Yes.** See F-16 and the connection flood in the [list](../SECURITY.md#known-limitations). |
| Does it hide that two computers communicate? | No. Addresses, times and amounts are visible. |
| Is the user anonymous? | By design at both ends, without a guarantee: the network next to the client sees only the server, and the website sees only the address of the server. The operator of the server sees which device connects where. |
| Can a network recognize or block the relay? | It is designed to avoid that. Not examined. |
| May the server have a public address? | Not while F-16 is open. |

## Source code and server are two things

Publishing the source code gives readers no access to anything: it contains no passwords, keys or addresses of a real installation. A running server is different. Its port accepts data from everybody who can reach it, and that is where the open problems count. Keep the server on `127.0.0.1`, in a lab or on a private network, even though the code is public.

## What protects what

| Threat | Protection | What remains |
|---|---|---|
| Reading or changing traffic between client and server | TLS 1.3 from client to gateway | Addresses, times and amounts. Whoever controls the server can read plain HTTP. |
| A false server | The client accepts only the certificate from its profile | Whoever can replace profile **and** unlock code can choose the server |
| Use without permission | A random 256-bit token for each device; the server stores only its hash; expiry date; revocation within about a second | A copied token works until it is revoked or expires |
| Use of the server to reach internal systems | Only ports 80 and 443, only public addresses, all addresses of a name are checked | Your own public infrastructure has to be blocked with `--deny-net` |
| A stolen profile file | AES-256, random unlock code that is never stored | Malware or an administrator on the client computer |
| One user takes everything | Limits for sessions and time | The limits do not stop senders without credentials (F-16) |
| A website attacks the dashboard through the administrator's browser | Extra header, no access for other websites, no display in frames | A stolen administrator password |
| An old backup brings back revoked devices | A restored copy has all devices disabled | Staff passwords are those of the backup |
| Harmful specification or model file | Checksum of the model, test by Proteus, separate process | The test is not a sandbox. Use only files that you generated. |

## Who can see what

| Who | Sees |
|---|---|
| Network between client and server | Both IP addresses, port, times, amounts |
| Operator of the server | IP address and device of the user, names and addresses of the websites, times, amounts, and the content of plain HTTP |
| Name server used by the server | Names of the websites, asked by the server |
| Website | Address of the server and everything the application sends |
| Other programs on the client computer | With the password: the local proxy. In password-free mode: everybody on that computer can use it. |
| Database and backups | Users, devices, expiry dates, token hashes, specifications, administrative actions. No list of visited websites. |

The relay moves trust: the operator of the server sees what the Internet provider of the user saw before.

## What the relay never does

It does not change the network settings of the computer, does not route other programs, does not carry UDP and does not stop a program from connecting directly. It has no kill switch.

## Before you run a server for others

1. Do not open it to the Internet.
2. Run it as its own user without special rights, with the limits of the [service unit](LINUX.md#run-as-a-system-service).
3. Allow the data port only for the computers that need it. In front of it, limit simultaneous connections per source in the firewall. This helps against connection floods, not against F-16.
4. Limit outgoing connections of the server with a second firewall rule.
5. Generate your own specification. Never use the ones in `tests/fixtures/`.
6. Encrypt backups. They contain the private key.
7. Tell your users what the operator can see.
