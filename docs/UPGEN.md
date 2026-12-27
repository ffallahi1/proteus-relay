# UPGen in this project

[UPGen](https://github.com/unblockable/upgen) is a research program by Wails, Jansen, Johnson, Sherr and contributors. It generates random descriptions of network protocols, called Protocol Specification Files (PSF). A PSF defines messages, fields, their order and the ciphers. [Proteus](PROTEUS.md) reads such a file and speaks the protocol.

This is the beginning of the message format in one of the test specifications, `tests/fixtures/candidate-702.psf`:

```text
DEFINE handshake1
{ NAME: type ; TYPE: [ u8 ; 1 ] },
{ NAME: nonce ; TYPE: [ u8 ; 12 ] },
{ NAME: reserved ; TYPE: [ u8 ; 1 ] },
{ NAME: extra ; TYPE: [ u8 ; 1 ] },
{ NAME: ephemeral_key ; TYPE: [ u8 ; 32 ] },
{ NAME: msg_mac ; TYPE: [ u8 ; 16 ] };
```

This project uses UPGen without changes. The copy in `vendor/upgen/` is identical to revision `f7dc3a6`.

## How UPGen and Proteus work together here

```mermaid
flowchart TB
  subgraph make["Make a specification, on the administrator's computer"]
    direction LR
    model["Example model<br/>by the authors"] --> up["UPGen"]
    up --> psf["Specification<br/>(PSF)"]
    psf --> chk{"proteus<br/>check"}
  end

  subgraph use["Use it in the relay"]
    direction LR
    db["Server:<br/>stage, activate"] --> srv["Proteus server"]
    db --> prof["Encrypted profile<br/>for each device"]
    prof --> clt["Proteus client"]
    clt <==>|"generated protocol"| srv
  end

  make -->|"only if the check passes"| use
```

UPGen is needed only to make a specification. Server and client contain Proteus, but not UPGen.

## Generate a specification

The computer needs Python 3.12, uv, curl, Internet access and several gigabytes of free space, because UPGen uses PyTorch. It does not have to be the server. Use one that nobody else uses: a package that is installed here has [known vulnerabilities](../SECURITY.md#notices-about-dependencies).

```sh
.venv/bin/python scripts/generate.py private.psf
```

The script downloads the example model, compares its SHA-256 with `protocol/pins.json`, installs UPGen with pinned packages, generates **one** specification and tests it with Proteus. Only a specification that passes is saved.

Not every generated specification passes: in a test, Proteus accepted 33 of 48. If the script reports that Proteus could not verify the specification, run it again.

> In the last test run this command could not finish, because the test network did not allow the PyTorch download server. The generator itself was tested with the same PyTorch version from another source.

`--seed 702` repeats most of the choices. The result still differs in a few places each time, for example in the random password. Keep the file itself if you need exactly the same protocol again.

## Use it

```sh
digest=$(./run --state relay-state stage private.psf)
./run --state relay-state activate "$digest"
```

* `stage` checks the file again and stores it under its SHA-256. The running server is not affected.
* `activate` selects it for the **next start** of the server.

A specification is not a password: everybody with a profile has it. But treat it as confidential, because an observer who has it can recognize the protocol.

## Change the specification

A server runs one specification at a time, and every client needs the same one. So plan a change:

1. Make a [backup](OPERATIONS.md#backup-and-restore). Note the current digest from the dashboard.
2. Generate, `stage` and `activate` the new specification.
3. Issue new profiles with `./run … issue`. The command line uses the selected specification. The dashboard uses the running one, so do not use it for this step.
4. Restart the server. Clients with old profiles cannot connect any more. Give out the new profiles.
5. If something is wrong, `activate` the old digest and restart. The old profiles work again.

If a transition without interruption is necessary, run a second server with its own state folder and port.

## What this does not show

The authors of UPGen studied how well their generated protocols hide among other unknown encrypted protocols. This project did not repeat that. The relay adds its own behavior to the traffic, for example a TLS handshake inside each connection, and nobody has examined what that changes. Do not conclude that the relay is hard to detect or to block.
