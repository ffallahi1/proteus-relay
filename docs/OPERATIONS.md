# Operating a server

Tasks after the [installation](LINUX.md). `DIR` stands for the state folder.

## Is it working?

* `GET /api/status` or the first line of the [dashboard](API_AND_DASHBOARD.md#dashboard): version, running specification, sessions.
* The best test is a real one: connect a client and request a page.

The byte counters start at zero with every start of the server.

## Users and devices

One user can have several devices. Issue a profile for each device, not one for all, so that you can revoke a lost device alone.

* **Lost or suspicious device:** revoke it at once.
* **Planned renewal:** issue a new profile, let the user test it, then revoke the old device.
* **Lost unlock code:** revoke and issue again.

## Backup and restore

```sh
./run --state DIR backup /secure/place/relay-backup
```

The target folder must not exist. The command copies the database consistently while the server runs, checks it and adds certificate and key.

**The backup contains the private key of the server.** Encrypt the place where you keep it and limit the access. Keep a copy of your systemd unit and firewall rules separately; they are not in the backup.

Restore into a **new** folder, with the server stopped:

```sh
./run --state DIR-restored restore /secure/place/relay-backup
```

All devices in the restored copy are disabled. Otherwise an old backup would bring back devices that you have revoked in the meantime. Issue new profiles. Reset the staff passwords if the backup is old. Never run two servers with copies of the same state.

## Update

Read the [changelog](../CHANGELOG.md), make a backup, install the new version in a new folder and start it with the same state folder. See [upgrade](INSTALLATION.md#upgrade).

## Certificate

The certificate is valid for one year. Show the end:

```sh
openssl x509 -in DIR/server.pem -noout -enddate
```

There is no renewal in place. Set up a new state folder with `init`, issue new profiles and retire the old one. Do the same if the private key may have been copied.

## Records

* The dashboard shows the last 100 administrative actions. Older ones stay in the database. There is no automatic deletion.
* The server does not record which websites users visit. The Proteus process runs without a log. The operating system, a firewall, the name resolver or the network can keep their own records.

## After a problem

| What happened | What to do |
|---|---|
| A profile or token was seen by others | Revoke the device, issue a new one |
| A staff password was seen by others | `reset-staff`, then restart the server |
| The private key or the state folder was copied | New state folder, new profiles, retire the old server |
| The specification became known | [Change the specification](UPGEN.md#change-the-specification) |
