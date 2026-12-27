import asyncio
import base64
import hashlib
import ipaddress
import os
import socket
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import httpx

from relay import WIRE
from relay.cli import backup, main
from relay.client import Client
from relay.network import Policy, close
from relay.profile import provision, tls_client, tls_server, unlock
from relay.store import Store, initialize, now, pin

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "tests" / "fixtures" / "candidate-702.psf"
DATA = os.urandom(256 * 1024)


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def encode_host(host):
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        data = host.encode()
        return bytes([3, len(data)]) + data
    return (b"\x01" if ip.version == 4 else b"\x04") + ip.packed


async def http_endpoint(r, w):
    try:
        await r.readuntil(b"\r\n\r\n")
        w.write(
            f"HTTP/1.1 200 OK\r\nContent-Length: {len(DATA)}\r\nConnection: close\r\n\r\n".encode()
            + DATA
        )
        await w.drain()
    except (OSError, EOFError):
        pass
    finally:
        await close(w)


async def echo(r, w):
    try:
        while data := await r.read(65536):
            w.write(data)
            await w.drain()
    finally:
        await close(w)


class Service(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "state"
        self.public = free_port()
        self.port = free_port()
        self.staff = initialize(self.root, "127.0.0.1", self.public, "Local verification")
        self.store = Store(self.root)
        data = SPEC.read_bytes()
        self.digest = self.store.stage(data)
        self.store.activate(self.digest)
        uid = self.store.add_user("Study")
        self.did, bundle, code = provision(self.store, self.digest, uid, "Workstation", 1)
        self.profile = unlock(bundle, code)
        self.origins = {}
        for name, handler, ctx in [
            ("http", http_endpoint, None),
            ("https", http_endpoint, tls_server(self.root)),
            ("echo", echo, None),
        ]:
            origin = await asyncio.start_server(handler, "127.0.0.1", 0, ssl=ctx)
            self.origins[name] = origin.sockets[0].getsockname()[1]
            self.addAsyncCleanup(self.close_listener, origin)
        self.proc = None
        self.addAsyncCleanup(self.stop_service)
        await self.start_service()
        self.client = Client(self.profile)
        self.local = await self.client.start(0)
        self.addAsyncCleanup(self.client.stop)
        self.api = httpx.AsyncClient(
            base_url=f"https://127.0.0.1:{self.port}",
            verify=tls_client(self.profile["cert"]),
            auth=("admin", self.staff["admin"]),
            trust_env=False,
        )
        self.addAsyncCleanup(self.api.aclose)

    async def close_listener(self, s):
        s.close()
        await s.wait_closed()

    async def start_service(self):
        args = [
            sys.executable,
            "-m",
            "relay.cli",
            "--state",
            str(self.root),
            "serve",
            "--admin-port",
            str(self.port),
        ]
        for port in self.origins.values():
            args += ["--lab-port", str(port)]
        self.proc = await asyncio.create_subprocess_exec(
            *args, cwd=ROOT, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
        )
        async with asyncio.timeout(12):
            line = await self.proc.stdout.readline()
            if not line.startswith(b"Ready:"):
                raise RuntimeError((await self.proc.communicate())[1].decode()[-1500:])

    async def stop_service(self):
        if self.proc and self.proc.returncode is None:
            self.proc.terminate()
            try:
                async with asyncio.timeout(8):
                    await self.proc.wait()
            except TimeoutError:
                self.proc.kill()
                await self.proc.wait()
                raise
        self.proc = None

    async def socks(self, host, port):
        r, w = await asyncio.open_connection("127.0.0.1", self.local)
        try:
            w.write(b"\x05\x01\x02")
            assert await r.readexactly(2) == b"\x05\x02"
            pw = self.client.password.encode()
            w.write(b"\x01\x05relay" + bytes([len(pw)]) + pw)
            assert await r.readexactly(2) == b"\x01\x00"
            w.write(b"\x05\x01\x00" + encode_host(host) + struct.pack("!H", port))
            await w.drain()
            return r, w, (await r.readexactly(10))[1]
        except BaseException:
            await close(w)
            raise

    async def fetch(self, name, host="localhost"):
        r, w, code = await self.socks(host, self.origins[name])
        self.assertEqual(code, 0)
        try:
            if name == "https":
                await w.start_tls(tls_client(self.profile["cert"]), server_hostname="localhost")
            w.write(b"GET /file HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
            await w.drain()
            headers = await r.readuntil(b"\r\n\r\n")
            self.assertIn(b"200 OK", headers)
            result = await r.readexactly(len(DATA))
            self.assertEqual(hashlib.sha256(result).digest(), hashlib.sha256(DATA).digest())
        finally:
            await close(w)

    async def test_http_https_file_concurrency_and_dns(self):
        async with asyncio.timeout(18):
            await asyncio.gather(*(self.fetch(name) for name in ["http", "https"] * 3))

    async def test_half_close_and_isolation(self):
        async def transfer():
            r, w, code = await self.socks("127.0.0.1", self.origins["echo"])
            self.assertEqual(code, 0)
            payload = os.urandom(39021)
            w.write(payload)
            w.write_eof()
            self.assertEqual(await r.read(), payload)
            await close(w)

        async with asyncio.timeout(10):
            await asyncio.gather(*(transfer() for _ in range(4)))

    async def test_revocation_closes_open_and_next_connection(self):
        r, w, code = await self.socks("localhost", self.origins["echo"])
        self.assertEqual(code, 0)
        result = await self.api.delete(f"/api/devices/{self.did}", headers={"X-Relay-Action": "1"})
        self.assertEqual(result.status_code, 200)
        async with asyncio.timeout(4):
            self.assertEqual(await r.read(), b"")
        await close(w)
        r, w, code = await self.socks("localhost", self.origins["echo"])
        self.assertEqual(code, 2)
        await close(w)

    async def test_expiry_denied(self):
        with self.store.db() as db:
            db.execute("UPDATE devices SET expires=?", (now() - 1,))
        r, w, code = await self.socks("localhost", self.origins["http"])
        self.assertEqual(code, 2)
        await close(w)

    async def test_policy_loopback_auth_and_remote_dns(self):
        r, w = await asyncio.open_connection("127.0.0.1", self.local)
        w.write(b"\x05\x01\x00")
        self.assertEqual(await r.readexactly(2), b"\x05\xff")
        await close(w)
        for host, port in [
            ("127.0.0.1", self.port),
            ("::1", self.port),
            ("example.invalid", self.origins["http"]),
        ]:
            _, w, code = await self.socks(host, port)
            self.assertEqual(code, 2)
            await close(w)

    async def test_restart_and_manual_reconnect(self):
        await self.stop_service()
        _, w, code = await self.socks("localhost", self.origins["http"])
        self.assertNotEqual(code, 0)
        await close(w)
        await self.start_service()
        await self.fetch("http")
        await self.client.stop()
        self.local = await self.client.start(0)
        await self.fetch("https")

    async def test_admin_and_device_enrollment(self):
        self.assertEqual((await self.api.get("/", auth=None)).status_code, 401)
        self.assertEqual((await self.api.get("/openapi.json", auth=None)).status_code, 401)
        self.assertEqual((await self.api.get("/")).status_code, 200)
        headers = {"X-Relay-Action": "1"}
        self.assertEqual((await self.api.post("/api/users", json={"name": "A"})).status_code, 403)
        self.assertEqual(
            (
                await self.api.post(
                    "/api/users",
                    json={"name": "A"},
                    headers=headers,
                    auth=("observer", self.staff["observer"]),
                )
            ).status_code,
            403,
        )
        u = await self.api.post("/api/users", json={"name": "A"}, headers=headers)
        self.assertEqual(u.status_code, 201)
        result = await self.api.post(
            "/api/devices", headers=headers, json={"user_id": u.json()["id"], "label": "Second"}
        )
        self.assertEqual(result.status_code, 201)
        payload = result.json()
        b = base64.b64decode(payload["profile"])
        with self.assertRaises(ValueError):
            unlock(b, "wrong")
        p = unlock(b, payload["unlock_code"])
        self.assertTrue(self.store.authorize(bytes.fromhex(p["token"])))
        text = (await self.api.get("/api/inventory")).text
        for secret in (self.profile["token"], p["token"], payload["unlock_code"]):
            self.assertNotIn(secret, text)
        self.assertEqual((await self.api.get("/api/status")).json()["active"], self.digest)
        reg = await self.api.post(
            "/api/servers",
            headers=headers,
            json={"name": "Second", "endpoint": "192.0.2.4", "port": 8443},
        )
        self.assertEqual(reg.status_code, 201)
        self.assertEqual(
            (await self.api.get("/api/servers")).json()["registered"][0]["name"], "Second"
        )
        self.assertEqual(
            (
                await self.api.put("/api/settings", headers=headers, json={"name": "Renamed"})
            ).status_code,
            200,
        )
        self.assertEqual((await self.api.get("/api/status")).json()["name"], "Renamed")

    async def test_wrong_server_token_and_wire(self):
        other = Path(self.tmp.name) / "other"
        initialize(other, "127.0.0.1", self.public, "Other")
        for substitution in (
            {"cert": (other / "server.pem").read_text()},
            {"token": os.urandom(32).hex()},
        ):
            client = Client(self.profile | substitution)
            with self.assertRaises(Exception):
                await client.start(0)
            self.assertEqual(client.state, "Error")
        r, w = await self.client.dial()
        w.write(bytes([WIRE + 1]) + self.client.preface[1:] + b"P")
        self.assertEqual(await r.readexactly(1), b"\x01")
        await close(w)


class Offline(unittest.TestCase):
    def test_address_policy(self):
        policy = Policy("8.8.4.4", deny=["93.184.0.0/16"])
        for addr in (
            "0.0.0.0",
            "10.8.0.1",
            "169.254.169.254",
            "127.0.0.1",
            "100.64.0.1",
            "224.0.0.1",
            "192.0.2.1",
            "::1",
            "ff02::1",
            "fc00::1",
            "fe80::1",
            "::ffff:127.0.0.1",
            "64:ff9b::7f00:1",
            "2002:7f00:1::",
            "8.8.4.4",
            "93.184.1.2",
        ):
            self.assertFalse(policy.permits(ipaddress.ip_address(addr), 443), addr)
        self.assertTrue(policy.permits(ipaddress.ip_address("1.1.1.1"), 443))
        self.assertTrue(policy.permits(ipaddress.ip_address("2606:4700:4700::1111"), 80))
        self.assertFalse(policy.permits(ipaddress.ip_address("1.1.1.1"), 22))

    def test_specs_backup_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "state"
            initialize(root, "127.0.0.1", 8443, "Lab")
            s = Store(root)
            for spec in sorted(SPEC.parent.glob("*.psf")):
                main(["--state", str(root), "stage", str(spec)])
                selected = pin(spec.read_bytes())
                s.activate(selected)
            broken = Path(d) / "bad.psf"
            broken.write_text("invalid spec")
            with self.assertRaises(ValueError):
                main(["--state", str(root), "stage", str(broken)])
            self.assertEqual(s.settings()["active"], selected)
            _, token, _ = s.issue(s.add_user("restore test"), "before snapshot", 1)
            with s.db() as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 2)
            backup(s, Path(d) / "backup")
            restored = Store(Path(d) / "restored")
            main(["--state", str(restored.root), "restore", str(Path(d) / "backup")])
            self.assertIsNone(restored.authorize(token))
            self.assertTrue(s.authorize(token))
            pw = restored.reset_staff("admin")
            self.assertTrue(restored.valid_staff("admin", pw))
            self.assertEqual(restored.spec(selected), s.spec(selected))
            self.assertEqual(
                restored.root.joinpath("server.key").read_bytes(),
                root.joinpath("server.key").read_bytes(),
            )
            with self.assertRaises(FileExistsError):
                backup(s, restored.root)
