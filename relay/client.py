import asyncio
import base64
import contextlib
import hmac
import tempfile
from pathlib import Path

from . import WIRE
from .network import BAD_COMMAND, DENIED, SHUTDOWN, Failure, Traffic, address, bridge, close
from .profile import tls_client
from .sidecar import Sidecar, endpoint, validate
from .store import write_private


class Client:
    def __init__(self, profile, allow_local=False):
        self.allow_local = allow_local
        self.p = profile
        self.tls = tls_client(profile["cert"])
        self.preface = (
            bytes([WIRE]) + bytes.fromhex(profile["digest"]) + bytes.fromhex(profile["token"])
        )
        self.password = profile["local_password"]
        self.server = self.child = self.tmp = None
        self.tasks = set()
        self.conns = set()
        self.stats = Traffic()
        self.state = "Disconnected"

    async def start(self, port=1080):
        if self.state not in {"Disconnected", "Error"}:
            raise RuntimeError("Client already running")
        self.state = "Connecting"
        try:
            self.tmp = tempfile.TemporaryDirectory()
            path = Path(self.tmp.name) / "active.psf"
            write_private(path, base64.b64decode(self.p["spec"], validate=True))
            await asyncio.to_thread(validate, path)
            self.child = Sidecar()
            self.transport = await self.child.start(
                "client", path, "127.0.0.1:0", endpoint(self.p["endpoint"], self.p["port"])
            )
            # The transport has read the specification once it is ready and never opens it again.
            # Delete the decrypted copy now: stop() does not run when the process is killed, the
            # user signs out of Windows or a graphical session ends (F-23).
            with contextlib.suppress(OSError):
                path.unlink()
            await self.probe()
            self.server = await asyncio.start_server(self.handle, "127.0.0.1", port)
            self.state = "Connected"
            return self.server.sockets[0].getsockname()[1]
        except BaseException:
            await self.stop()
            self.state = "Error"
            raise

    async def dial(self):
        return await asyncio.open_connection(
            "127.0.0.1",
            self.transport,
            ssl=self.tls,
            server_hostname="relay.internal",
            ssl_handshake_timeout=5,
            ssl_shutdown_timeout=SHUTDOWN,
        )

    async def probe(self):
        async with asyncio.timeout(9):
            r, w = await self.dial()
            try:
                w.write(self.preface + b"P")
                await w.drain()
                if await r.readexactly(1) != b"\0":
                    raise Failure(DENIED)
            finally:
                await close(w)

    async def stop(self):
        self.state = "Disconnecting"
        if self.server:
            self.server.close()
        # A stream whose local application has stopped reading cannot be closed gracefully: its
        # write buffer never drains, so server.wait_closed() below would wait forever (F-12).
        # Abort the open connections so the handlers finish and the listener can close.
        for conn in list(self.conns):
            with contextlib.suppress(Exception):
                conn.transport.abort()
        tasks = list(self.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if self.server:
            await self.server.wait_closed()
            self.server = None
        if self.child and hasattr(self.child, "p"):
            await self.child.stop()
        self.child = None
        if self.tmp:
            self.tmp.cleanup()
        self.tmp = None
        self.state = "Disconnected"

    async def handle(self, r, w):
        task = asyncio.current_task()
        if len(self.tasks) >= 24:
            await close(w)
            return
        self.tasks.add(task)
        self.conns.add(w)
        remote = None
        stage = "greeting"
        try:
            async with asyncio.timeout(12):
                version, n = await r.readexactly(2)
                if version != 5:
                    return
                methods = await r.readexactly(n)
                if self.allow_local and 0 in methods:
                    w.write(b"\x05\x00")
                    await w.drain()
                else:
                    if 2 not in methods:
                        w.write(b"\x05\xff")
                        await w.drain()
                        return
                    w.write(b"\x05\x02")
                    await w.drain()
                    ver, n = await r.readexactly(2)
                    user = await r.readexactly(n)
                    n = (await r.readexactly(1))[0]
                    password = await r.readexactly(n)
                    if (
                        ver != 1
                        or user != b"relay"
                        or not hmac.compare_digest(password, self.password.encode())
                    ):
                        w.write(b"\x01\x01")
                        await w.drain()
                        return
                    w.write(b"\x01\x00")
                    await w.drain()
                stage = "request"
                if await r.readexactly(3) != b"\x05\x01\x00":
                    raise Failure(BAD_COMMAND)
                _, _, raw = await address(r)
                remote = await self.dial()
                self.conns.add(remote[1])
                rr, rw = remote
                rw.write(self.preface + b"C" + raw)
                await rw.drain()
                code = (await rr.readexactly(1))[0]
                if code:
                    raise Failure(code)
                w.write(b"\x05\x00\x00\x01" + bytes(6))
                await w.drain()
                stage = "stream"
            await bridge((r, w), remote, self.stats)
        except (OSError, EOFError, Failure, ValueError) as e:
            if stage == "request":
                w.write(bytes([5, e.code if isinstance(e, Failure) else 1, 0, 1]) + bytes(6))
                with contextlib.suppress(OSError):
                    await w.drain()
        finally:
            self.conns.discard(w)
            if remote:
                self.conns.discard(remote[1])
            try:
                if remote:
                    await close(remote[1])
                await close(w)
            finally:
                self.tasks.discard(task)
