# Frequently asked questions

## Is this a VPN?

No. A VPN carries the traffic of the whole computer. This relay carries TCP connections of the applications that you set to use its SOCKS5 proxy. UDP and all other programs keep their normal route.

## Does it make me anonymous?

No. The operator of the server sees which device connects to which website. Somebody who watches the network sees that you communicate with the server, when, and how much.

## Does it get around censorship?

That has not been tested, and the project does not claim it. UPGen and Proteus are research on this question. The results in their papers were obtained with their setup, not with this relay.

## Can I run the server on a rented computer on the Internet?

The code is ready for a network address, but please don't. Everybody could then send data to the port, and [F-16](../SECURITY.md#known-limitations) has no tested protection. Use a lab, a private network or an [SSH tunnel](LINUX.md#allow-a-client-on-another-computer).

## Why is there TLS inside if the outer protocol encrypts already?

Because the outer protocol comes from research code that nobody has audited, and because it does not identify a user. TLS 1.3 is well examined. It proves the identity of the server and protects the device token and the data.

## What did this project add to UPGen and Proteus?

The relay around them: SOCKS5 client, gateway with rules for destinations, device profiles, revocation, database, API, dashboard, desktop client, tests and an adapter that ties Proteus to one fixed target. The generator and the transport engine are the work of [their authors](../README.md#credits).

## Why can Firefox not use the proxy with a password?

Its settings have no field for a SOCKS5 password. On a computer that you use alone, select **Allow all apps on this computer without a password** before you connect.

## Do client and server need the same version?

No. All versions from 0.1.0 to 0.1.4 work together. But both sides need the same protocol specification, and old versions have known defects. Use 0.1.4.

## Is there a client for macOS, Android or iOS?

No.

## Why are the built programs not in the repository?

They are large and change completely with every build. Git would keep every copy forever. They are attached to the [release](../../../releases) instead.

## May I use this code in my own project?

Yes, under the conditions of the BSD 3-Clause License. The parts of others have their own licenses. See the [license section](../README.md#license) of the README.

## Is "partially verified" a certificate?

No. It is the project's own description of its tests. [Verification](VERIFICATION.md) says what was tested, by whom, and what was not.
