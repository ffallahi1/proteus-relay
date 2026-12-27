# Server installation

## Supported and tested environment

The bundled release was built and exercised on Debian 13 x86-64 with glibc 2.41 and CPython 3.12.14. The included native Linux installer is per directory and uses uv to install hash-pinned Python packages. The wheel is pure Python and requires its matching external Rust executable. Ubuntu 24.04 LTS and other Linux targets should rebuild the Rust sidecar locally and run the acceptance suite before use. Do not assume an ELF built against a newer glibc will start on an older host.

Start with a single Linux host. The sample service budget is 384 MiB for the **running gateway**, 64 tasks and 1,024 file descriptors. Measure against your workload. Generating or building on a different machine keeps Torch, Cargo and compilers off the server. Reserve several GB for those development tools and their caches. No cloud services or paid dependencies are required.

## Initialize a persistent node

Install CPython 3.12, curl and uv. For a source rebuild also install Git, rustup, a C linker and build tools. Use a dedicated, unprivileged account and a state directory accessible only by that account. The `init` command creates a **new** directory, refuses an existing target, creates the server identity and prints the two generated management passwords once. Save them in a password manager. Both supplied settings below use loopback for the initial installation.

```sh
umask 077
sh scripts/install.sh
./run --state relay-state init --name "Local research relay" --endpoint 127.0.0.1 --port 8443
.venv/bin/python scripts/generate.py private.psf
digest=$(./run --state relay-state stage private.psf)
./run --state relay-state activate "$digest"
./run --state relay-state add-user operator-test
./run --state relay-state issue 1 workstation workstation.upclient --days 7
./run --state relay-state serve
```

Here user 1 is the first user in a fresh database. For existing installations use the ID returned by `add-user`. The issuance command prints a device ID and independently generated unlock code. Deliver the profile and code to the intended owner through separate authenticated channels. Never use an untrusted profile, even if it decrypts.

The management console listens at `https://127.0.0.1:9443/`. The self-signed certificate is unique to this installation. Retrieve `server.pem` through a trusted administrator channel and verify its SHA-256 fingerprint before trusting it. A command-line health check uses **only** this certificate and prompts for the observer password.

```sh
curl --cacert relay-state/server.pem --user observer https://127.0.0.1:9443/api/status
```

For a separate authorized host, choose its reachable numeric address in `init --endpoint` and bind the data plane to its intended interface using `serve --listen ADDRESS`. The first argument is advertised in profiles and the second controls the network listener. Add the node's other public addresses and any operator infrastructure to `--deny-net`. Management stays on loopback. Access it through a trusted administrative SSH tunnel. Only the chosen data port should be reachable by intended clients. Use the origin ACLs and egress firewall independently of application policy. No public deployment was performed for this release.

## Optional system service

Place the read-only application tree in `/opt/proteus-relay`. Create an unprivileged system account named `proteus-relay`, install the runtime there and prepare `/var/lib/proteus-relay` with owner `proteus-relay` and mode 0700. Run the preceding initialization, stage, activate and issuance commands as that user with `--state /var/lib/proteus-relay/state`. Copy `deployment/proteus-relay.service` into the system unit directory. Then run:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now proteus-relay.service
systemctl status proteus-relay.service
```

The supplied unit binds loopback. An operator can override the data listener at deployment time. The supervisor exits if the sidecar exits. systemd applies restart, privilege, memory and file-system limits. The release was tested with ordinary Linux processes. A boot under Ubuntu/systemd remains an acceptance check.

## Optional Compose configuration

The Linux-only example uses host networking so that loopback for administration stays on the host. For this example initialize a non-demo local state first. Set `RELAY_STATE` to its absolute path, `RELAY_UID` and `RELAY_GID` to its numeric owner's ID and group. Stop any existing server using the same state and ports. From the source root run `docker compose -f deployment/compose.yaml config` followed by `docker compose -f deployment/compose.yaml up --build -d`. Stop with `docker compose -f deployment/compose.yaml down`. The container image recipe uses the release wheel, Debian-compatible Linux binary and locked runtime dependencies. The daemon, image build, host network behavior and Docker restart policy were not exercised here. Record the tested base-image digest for any external deployment.
