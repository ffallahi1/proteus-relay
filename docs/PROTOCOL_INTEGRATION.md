# Generating and rolling out a PSF

Run these commands from the repository root after installing the server. The generator host needs Python 3.12, uv, curl, internet access to the model and package sources, and disk space for CPU PyTorch. The server and desktop need none of the model files.

```sh
.venv/bin/python scripts/generate.py private.psf
./run --state relay-state stage private.psf
```

The first command downloads the pinned model, verifies its digest before deserializing the pickle files, installs the locked generator and calls the official `upgen-generate` entry point. It emits exactly one candidate. It runs the production sidecar's `check --num-bytes 65536` with a timeout and saves a successful candidate to a new owner-only file. A failed check raises an error. Trying another sample requires an explicit new run. Use `--seed 702` for a repeatable parameter-sampling exercise. Use a saved SHA-256 and the same original bytes for bit-for-bit replay.

`stage` independently checks a private snapshot of the bytes. It returns the 64-character SHA-256 and stores immutable content by that digest in the database. Generation and staging never change the running configuration. `activate DIGEST` selects a staged candidate for the **next process start**. The dashboard shows both the running and selected digests. CLI issuance targets the selected digest. Dashboard issuance targets the running digest.

1. Record the old digest and take a backup. Stage and select the candidate.
2. Use CLI issuance to prepare an encrypted profile for a test device. Exercise the candidate against a separate test installation before switching a shared service.
3. Restart the server, import the corresponding new profile and perform an authenticated transfer. Other clients using the old PSF need the matching update.
4. On failure, select the old digest and restart. Previously issued, unrevoked profiles for that digest work again. The old specification remains addressable. If a secret was exposed, revoke affected devices and distribute fresh credentials.

There is one active PSF per data listener. Rotation requires a coordinated maintenance window. For overlapping generations, operate independent instances on distinct ports with independent state and profiles.
