# Troubleshooting

| Symptom | How to distinguish the cause | Recovery |
|---|---|---|
| Desktop import fails | Check that the download is a complete .upclient file and the unlock code belongs to this device. | Ask for a new device profile and revoke the abandoned one. |
| Cannot verify the server | Check the clock, enrolled certificate expiry, active digest and reachability of the numeric endpoint. | Use the matching trusted profile or rotate the server identity and re-enroll. Do not turn off verification. |
| Check or generation fails | Run `bin/proteus check FILE --num-bytes 65536` offline on the trusted candidate. Compare sidecar version and digest. | Keep using the active configuration. Generate and validate a new candidate. |
| Local port is busy | Another proxy or a second client may be using 1080. | Choose a free local port and update your application's proxy settings. |
| Browser connects but the origin does not load | Use the demo's SOCKS5h curl command. Check local authentication, proxy DNS, bypass settings, allowed ports and device expiry. | Configure a supported TCP path. Use the single-user option only if its local access policy is acceptable. |
| Management page returns 401 or 403 | 401 requests a valid admin or observer password. Mutations require the admin and the intent header. | Sign in with the right role. Lost passwords can be reset from the operating-system account. |
| Admin login returns 429 | Too many uncached logins in a rolling minute, including invalid attempts. | Wait one minute, then sign in using valid credentials. |
| Proxy drops an open session | Possible causes include revocation, an idle stream, a one-hour transport limit, process restart or database failure. | Inspect aggregate status, test the local controlled endpoint and reconnect. Application replay is the application's responsibility. |
| Server was selected but the client cannot connect after rotation | Compare the running vs selected digest in the dashboard. CLI issuance after activation may produce a next-generation profile. | Restart during the maintenance window or select the prior digest and restart. |
| Linux binary reports a glibc or Tk error | Compare CPU architecture, OS version, display session and executable temporary directory. | Build the sidecar and desktop on the intended OS and run the packaged test. |
| Database schema or private key error | Confirm the state directory, OS account, schema/version compatibility and certificate pair. | Restore to a fresh directory, verify, reprovision and then switch the service. |
