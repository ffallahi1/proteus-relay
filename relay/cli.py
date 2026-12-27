import argparse
import asyncio
import contextlib
import getpass
import ipaddress
import shutil
import sqlite3
import tempfile
from pathlib import Path

from . import VERSION
from .client import Client
from .network import Gateway, Policy
from .profile import MAX_BUNDLE, MAX_SPEC, provision, unlock
from .sidecar import Sidecar, endpoint, validate
from .store import Store, audit, initialize, write_private


async def serve(store, listen, admin, lab_ports, deny):
    import uvicorn

    from .management import app_for

    cfg = store.settings()
    if lab_ports and not ipaddress.ip_address(listen).is_loopback:
        raise ValueError("Lab listeners must use loopback")
    digest = cfg["active"]
    gateway = Gateway(store, digest, Policy(cfg["endpoint"], lab_ports, deny))
    inner = await gateway.start()
    child = Sidecar()
    try:
        with tempfile.TemporaryDirectory(dir=store.root) as temp:
            psf = Path(temp) / "live.psf"
            write_private(psf, store.spec(digest))
            listen_port = await child.start(
                "server", psf, endpoint(listen, cfg["port"]), endpoint("127.0.0.1", inner)
            )
            api = uvicorn.Server(
                uvicorn.Config(
                    app_for(store, gateway),
                    host="127.0.0.1",
                    port=admin,
                    access_log=False,
                    log_level="warning",
                    ssl_certfile=str(store.root / "server.pem"),
                    ssl_keyfile=str(store.root / "server.key"),
                    proxy_headers=False,
                    limit_concurrency=32,
                    timeout_graceful_shutdown=5,
                )
            )
            api_task = asyncio.create_task(api.serve())
            child_task = asyncio.create_task(child.p.wait())
            try:
                while not api.started and not api_task.done():
                    await asyncio.sleep(0.025)
                if not api.started:
                    raise RuntimeError("Management listener unavailable")
                print(
                    f"Ready: data {listen_port}, management https://127.0.0.1:{admin}", flush=True
                )
                done, _ = await asyncio.wait(
                    [api_task, child_task], return_when=asyncio.FIRST_COMPLETED
                )
                if child_task in done:
                    raise RuntimeError("Transport stopped")
                await api_task
            finally:
                api.should_exit = True
                await child.stop()
                await asyncio.gather(child_task, api_task, return_exceptions=True)
    finally:
        if hasattr(child, "p"):
            await child.stop()
        await gateway.stop()


def backup(src, dest, *, restore=False):
    # The certificate pair is immutable for a running installation. SQLite's
    # backup API provides a consistent database image even with active users.
    dest = dest.resolve()
    if dest.exists():
        raise FileExistsError("Destination already exists")
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(dir=dest.parent))
    try:
        for item in ("server.pem", "server.key"):
            write_private(temp / item, (src.root / item).read_bytes())
        write_private(temp / "relay.sqlite3", b"")
        with (
            src.db() as source,
            contextlib.closing(sqlite3.connect(temp / "relay.sqlite3")) as target,
        ):
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Damaged database")
        from .profile import tls_server

        tls_server(temp)
        restored = Store(temp)
        restored.settings()
        if restore:
            with restored.db() as db:
                db.execute("UPDATE devices SET revoked=1")
                audit(db, "operator", "restore.disable_devices", "all")
        temp.rename(dest)
    finally:
        if temp.exists():
            shutil.rmtree(temp)


def load_profile(path, password):
    with open(path, "rb") as f:
        return unlock(f.read(MAX_BUNDLE + 1), password)


async def client_cli(profile, port, allow_local):
    client = Client(profile, allow_local)
    bound = await client.start(port)
    try:
        print(f"SOCKS5 127.0.0.1:{bound}", flush=True)
        if not allow_local:
            print(f"User relay, password {client.password}", flush=True)
        await client.child.p.wait()
        raise RuntimeError("Transport stopped")
    finally:
        await client.stop()


def main(argv=None):
    p = argparse.ArgumentParser(prog="relay")
    p.add_argument("--version", action="version", version=VERSION)
    p.add_argument("--state", type=Path, default=Path("relay-state"))
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init")
    a.add_argument("--endpoint", default="127.0.0.1")
    a.add_argument("--port", type=int, default=8443)
    a.add_argument("--name", default="My relay")
    a = sub.add_parser("stage")
    a.add_argument("psf", type=Path)
    a = sub.add_parser("activate")
    a.add_argument("digest")
    a = sub.add_parser("add-user")
    a.add_argument("name")
    a = sub.add_parser("issue")
    a.add_argument("user", type=int)
    a.add_argument("label")
    a.add_argument("file", type=Path)
    a.add_argument("--days", type=int, default=30)
    a = sub.add_parser("revoke")
    a.add_argument("device", type=int)
    a = sub.add_parser("serve")
    a.add_argument("--listen", default="127.0.0.1")
    a.add_argument("--admin-port", type=int, default=9443)
    a.add_argument("--lab-port", action="append", type=int, default=[])
    a.add_argument("--deny-net", action="append", default=[])
    for cmd in ("backup", "restore"):
        sub.add_parser(cmd).add_argument("directory", type=Path)
    a = sub.add_parser("client")
    a.add_argument("profile", type=Path)
    a.add_argument("--port", type=int, default=1080)
    a.add_argument("--single-user", action="store_true")
    sub.add_parser("reset-staff").add_argument("role", choices=["admin", "observer"])
    sub.add_parser("desktop")
    args = p.parse_args(argv)
    s = Store(args.state.resolve())
    if args.cmd == "init":
        for role, pw in initialize(s.root, args.endpoint, args.port, args.name).items():
            print(f"{role}: {pw}")
    elif args.cmd == "stage":
        with args.psf.open("rb") as f:
            body = f.read(MAX_SPEC + 1)
        if len(body) > MAX_SPEC:
            raise ValueError("Specification too large")
        with tempfile.TemporaryDirectory(dir=s.root) as tmp:
            path = Path(tmp) / "candidate.psf"
            write_private(path, body)
            validate(path)
            print(s.stage(body))
    elif args.cmd == "activate":
        s.activate(args.digest)
    elif args.cmd == "add-user":
        if not 1 <= len(args.name) <= 80:
            raise ValueError("Invalid name")
        print(s.add_user(args.name))
    elif args.cmd == "issue":
        if not 1 <= args.days <= 90 or not 1 <= len(args.label) <= 80:
            raise ValueError("Invalid device parameters")
        did, file, code = provision(s, s.settings()["active"], args.user, args.label, args.days)
        try:
            write_private(args.file, file)
        except Exception:
            s.revoke(did)
            raise
        print(f"Device {did}\nUnlock code: {code}")
    elif args.cmd == "reset-staff":
        print(s.reset_staff(args.role))
    elif args.cmd == "revoke":
        if not s.revoke(args.device):
            raise ValueError("Unknown device")
    elif args.cmd == "backup":
        backup(s, args.directory)
    elif args.cmd == "restore":
        backup(Store(args.directory.resolve()), s.root, restore=True)
    elif args.cmd == "serve":
        if any(not 1 <= n <= 65535 for n in [args.admin_port, *args.lab_port]):
            raise ValueError("Invalid port")
        asyncio.run(serve(s, args.listen, args.admin_port, args.lab_port, args.deny_net))
    elif args.cmd == "client":
        asyncio.run(
            client_cli(
                load_profile(args.profile, getpass.getpass("Profile unlock code: ")),
                args.port,
                args.single_user,
            )
        )
    else:
        from .desktop import main as desktop

        desktop()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, RuntimeError, KeyError, sqlite3.Error) as e:
        raise SystemExit(str(e))
