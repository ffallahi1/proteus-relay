# Pictures

All screenshots show the real program in version 0.1.3. The windows and the dashboard of 0.1.4 are the same. Nothing in them was drawn or changed afterwards. They were cut to the window, and the number of colors was reduced to make the files smaller. They contain no passwords, unlock codes, names or addresses other than `127.0.0.1` and `localhost`. The profiles and servers in them were made for the pictures and have been deleted.

## Screenshots

| File | Shows | Made |
|---|---|---|
| [demo.gif](screenshots/demo.gif) | A complete short run in real time: not connected, connected, HTTP, HTTPS, forbidden destination, revoked device | Ubuntu 24.04, virtual X11 screen, 27 December 2026 |
| [server-start.png](screenshots/server-start.png) | Set up and start of a server in lab mode | the same |
| [linux-client.png](screenshots/linux-client.png) | Linux client, started with `./run desktop`, connected | the same |
| [linux-client-packaged.png](screenshots/linux-client-packaged.png) | The single-file program `packages/ProteusRelay`, connected | the same |
| [requests.png](screenshots/requests.png) | HTTP and HTTPS requests through the relay, and a refused destination | the same |
| [status.png](screenshots/status.png) | Status request to the API, listening ports | the same |
| [dashboard.png](screenshots/dashboard.png), [dashboard-full.png](screenshots/dashboard-full.png) | Dashboard during a download | Google Chrome, the same server |
| [windows-client.png](screenshots/windows-client.png), [windows-client-imported.png](screenshots/windows-client-imported.png) | Windows client | a real Windows 11 computer, 25 December 2026, during the [test](../VERIFICATION.md#windows-11) |

The websites in the pictures are test pages on the same computer.

## Diagrams

GitHub draws the diagrams in the documents from text (Mermaid). The files in [`diagrams/`](diagrams) are the same diagrams as pictures, for presentations. If you change a diagram in a document, make its picture again.

| Picture | From |
|---|---|
| [1-architecture.svg](diagrams/1-architecture.svg) | [Architecture](../ARCHITECTURE.md#the-complete-system) |
| [2-upgen-and-proteus.svg](diagrams/2-upgen-and-proteus.svg) | [UPGen](../UPGEN.md#how-upgen-and-proteus-work-together-here) |
| [3-client-server.svg](diagrams/3-client-server.svg) | [Client and server communication](../COMMUNICATION.md#one-connection-step-by-step) |
| [4-request-checks.svg](diagrams/4-request-checks.svg) | [SOCKS5, HTTP and HTTPS](../PROXY_BEHAVIOR.md#from-the-request-to-the-website) |
| [4-http-and-https.svg](diagrams/4-http-and-https.svg) | [SOCKS5, HTTP and HTTPS](../PROXY_BEHAVIOR.md#http-and-https) |
| [5-administration.svg](diagrams/5-administration.svg) | [API and dashboard](../API_AND_DASHBOARD.md#administrative-workflow) |
