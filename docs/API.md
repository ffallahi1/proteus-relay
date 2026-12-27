# Management API

Open the bundled [OpenAPI specification](openapi.json) or GET `/openapi.json` over the authenticated management listener. All endpoints, including the dashboard, static assets and schema, use HTTPS Basic authentication. Available roles are `admin` and read-only `observer`. Mutating endpoints require an additional `X-Relay-Action: 1` header. The reference server issues per-device credentials on behalf of registered users. End users enroll via an encrypted device file instead of creating passwords.

| Method and route | Result |
|---|---|
| GET /api/status | Local node health, application/wire versions, running and selected digest, counters and lab flag. |
| GET /api/inventory | Users, device metadata and revocation, PSF inventory, newest 100 audit events. |
| POST /api/users | JSON name, creates a customer and returns ID. Duplicate names return 409. |
| POST /api/devices | JSON user_id, label and days (1–90). Returns ID, base64 encrypted profile and unlock_code once. Unknown user returns 404. |
| DELETE /api/devices/{id} | Disable new admissions and end live streams at the next grant check. Repeating the request for an existing device succeeds. |
| GET /api/servers | Local endpoint and explicitly registered node inventory. |
| POST /api/servers | Register an inventory entry with name, numeric endpoint and port. Registration does not deploy software or grant remote control. |
| PUT /api/settings | Change displayed local name with JSON name. Existing bundles retain their original display name. |

Example for the administrator, with a prompted password:

```sh
curl --cacert relay-state/server.pem --user admin \
  -H 'Content-Type: application/json' -H 'X-Relay-Action: 1' \
  --data '{"name":"Research user"}' https://127.0.0.1:9443/api/users
```

Use the dashboard to save encrypted device files without writing secrets to shell history. Treat the returned unlock code and bundle as credentials. Local staff can manage active configuration and perform backups using the CLI. The operating-system boundary protects those operations.
