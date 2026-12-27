# API and dashboard

The server has one management interface with two faces: a dashboard for the browser and an HTTPS API with the same functions. Both listen on `127.0.0.1:9443` of the server and are not reachable from the network. How to open them: [Linux guide](LINUX.md#dashboard).

## Roles

| Role | May |
|---|---|
| `admin` | Read everything, add users, issue and revoke devices, change the server's display name |
| `observer` | Read only |

`init` creates both passwords. A lost password is replaced on the server with `./run --state DIR reset-staff admin`. The old one can work for up to 30 seconds more; restart the server if that matters.

Work on specifications, backups and passwords is possible on the command line of the server only.

## Administrative workflow

```mermaid
sequenceDiagram
  autonumber
  actor Admin as Administrator
  participant M as Dashboard or API
  participant DB as Database
  participant G as Gateway
  actor User
  Admin->>M: sign in over HTTPS
  Admin->>M: add user, issue profile
  M->>DB: device, token hash
  M-->>Admin: profile, unlock code
  Admin->>User: profile file
  Admin->>User: unlock code, in a different way
  User->>G: connect
  G->>DB: device valid?
  DB-->>G: yes
  G-->>User: connected
  Admin->>M: revoke the device
  M->>DB: mark as revoked
  loop every second
    G->>DB: check open sessions
  end
  G--xUser: connections end
```

## Dashboard

![Dashboard with users, devices and specifications](assets/screenshots/dashboard.png)

| Area | Shows and does |
|---|---|
| First line | Name of the server, `Online` or `Local test` (lab mode), active sessions, version |
| Users and devices | **Add user**. **Issue profile** for a device with a name and 1 to 90 days: the browser downloads the profile file, and the page shows the unlock code **once**. **Revoke** ends the access of one device. |
| Protocol specifications | SHA-256 of every stored specification and which one is running or selected for the next start |
| Recent administration | The last 100 administrative actions: time, role, action, object. Websites that users visit are not recorded. |

[The complete page](assets/screenshots/dashboard-full.png). If you lose an unlock code, revoke the device and issue a new one. The code is not stored anywhere.

## API

Every request needs HTTP Basic authentication over HTTPS. Requests that change something need the role `admin` and the header `X-Relay-Action: 1`. The header protects against websites that try to send such requests from the administrator's browser.

| Request | Body (JSON) | Result |
|---|---|---|
| `GET /api/status` | | Name, versions, running and selected specification, active sessions, transferred bytes since the start, lab mode |
| `GET /api/inventory` | | Users, devices, specifications, last 100 actions |
| `GET /api/servers` | | This server and the list of other servers |
| `POST /api/users` | `name` | `201`, number of the user |
| `POST /api/devices` | `user_id`, `label`, `days` (1 to 90) | `201`, device number, profile (Base64), unlock code |
| `DELETE /api/devices/{id}` | | Device revoked. Repeating it is harmless. |
| `POST /api/servers` | `name`, `endpoint`, `port` | `201`. Adds an entry to the list. It does not set up or control that server. |
| `PUT /api/settings` | `name` | New display name of this server |

The formal description is in [openapi.json](openapi.json), and the server offers it at `/openapi.json`.

```sh
curl --cacert relay-state/server.pem --user observer https://127.0.0.1:9443/api/status
```

```sh
curl --cacert relay-state/server.pem --user admin \
  -H 'Content-Type: application/json' -H 'X-Relay-Action: 1' \
  --data '{"name":"Second user"}' https://127.0.0.1:9443/api/users
```

curl asks for the password, so it does not end up in the history of the shell. `--cacert` accepts this server's certificate and no other. Do not use `-k`.

| Answer | Meaning |
|---|---|
| 401 | No or wrong password |
| 403 | Role `observer`, or the header `X-Relay-Action: 1` is missing |
| 404 | Unknown user or device |
| 409 | The name exists already |
| 422 | Invalid value |
| 429 | More than 20 sign-in attempts within a minute. Wait one minute. |
| 500 | Known error for a few invalid inputs, for example `NaN` as a number. Nothing is stored. |

![Status request and listening ports](assets/screenshots/status.png)
