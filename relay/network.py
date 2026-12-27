import asyncio
import contextlib
import ipaddress
import socket
import struct
import time
from collections import Counter
from dataclasses import dataclass

from . import WIRE
from .profile import tls_server

CHUNK = 16384
# Seconds asyncio may spend flushing a completed session's final TLS records before it aborts
# the connection and discards whatever is still buffered. One second was too short for a peer
# that reads slowly, so the tail of a half-closed transfer was lost without an error (F-10).
# A peer that stalls outright is still bounded by the 120 s idle limit in bridge() and, on the
# server, by the transport's 30 s drain after the gateway closes.
SHUTDOWN = 30
OK = 0
DENIED = 2
UNREACHABLE = 4
BAD_COMMAND = 7
BAD_ADDRESS = 8
# Drop translation/tunneling ranges that can embed IPv4 destinations.
SPECIAL = tuple(
    ipaddress.ip_network(x)
    for x in (
        "64:ff9b::/96",
        "64:ff9b:1::/48",
        "2001::/32",
        "2002::/16",
        "::ffff:0:0/96",
        "::/96",
        "192.88.99.0/24",
        "fec0::/10",
    )
)


class Failure(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"Request refused ({code})")


async def close(writer):
    if writer:
        writer.close()
        with contextlib.suppress(OSError, TimeoutError):
            async with asyncio.timeout(1):
                await writer.wait_closed()


async def address(reader):
    tag = await reader.readexactly(1)
    if tag == b"\x01":
        value = await reader.readexactly(4)
        raw = tag + value
        name = str(ipaddress.IPv4Address(value))
    elif tag == b"\x04":
        value = await reader.readexactly(16)
        raw = tag + value
        name = str(ipaddress.IPv6Address(value))
    elif tag == b"\x03":
        length = await reader.readexactly(1)
        value = await reader.readexactly(length[0])
        try:
            name = value.decode("ascii").rstrip(".")
        except UnicodeDecodeError:
            raise Failure(BAD_ADDRESS) from None
        if (
            not name
            or len(name) > 253
            or any(
                not label
                or len(label) > 63
                or label[0] == "-"
                or label[-1] == "-"
                or not all(c.isalnum() or c == "-" for c in label)
                for label in name.split(".")
            )
        ):
            raise Failure(BAD_ADDRESS)
        raw = tag + length + value
    else:
        raise Failure(BAD_ADDRESS)
    port = await reader.readexactly(2)
    return name, int.from_bytes(port, "big"), raw + port


class Policy:
    def __init__(self, endpoint, lab_ports=(), deny=()):
        self.lab_ports = frozenset(lab_ports)
        self.deny = tuple(ipaddress.ip_network(n) for n in [endpoint, *deny])

    def permits(self, ip, port):
        if self.lab_ports:
            return ip.is_loopback and port in self.lab_ports
        return (
            port in (80, 443)
            and ip.is_global
            and not ip.is_multicast
            and not ip.is_reserved
            and not ip.is_loopback
            and not ip.is_link_local
            and not any(ip in net for net in (*self.deny, *SPECIAL))
        )

    async def connect(self, name, port):
        if self.lab_ports and name not in ("localhost", "127.0.0.1", "::1"):
            raise Failure(DENIED)
        if port not in (self.lab_ports or (80, 443)):
            raise Failure(DENIED)
        infos = await asyncio.get_running_loop().getaddrinfo(name, port, type=socket.SOCK_STREAM)
        if not infos or any(
            not self.permits(ipaddress.ip_address(info[4][0]), port) for info in infos
        ):
            raise Failure(DENIED)
        # Connect to the vetted numeric socket address. Never repeat the name lookup.
        for family, kind, proto, _, sockaddr in infos:
            sock = socket.socket(family, kind, proto)
            sock.setblocking(False)
            try:
                async with asyncio.timeout(3):
                    await asyncio.get_running_loop().sock_connect(sock, sockaddr)
                return await asyncio.open_connection(sock=sock)
            except OSError:
                sock.close()
            except BaseException:
                sock.close()
                raise
        raise Failure(UNREACHABLE)


@dataclass
class Traffic:
    sent: int = 0
    received: int = 0


async def bridge(raw, framed, stats):
    # A zero-length record represents a TCP half-close inside TLS.
    rr, rw = raw
    fr, fw = framed
    last = time.monotonic()

    async def encode():
        nonlocal last
        while True:
            data = await rr.read(CHUNK)
            fw.write(struct.pack("!H", len(data)) + data)
            await fw.drain()
            last = time.monotonic()
            stats.sent += len(data)
            if not data:
                return

    async def decode():
        nonlocal last
        while True:
            n = int.from_bytes(await fr.readexactly(2), "big")
            if n > CHUNK:
                raise Failure(BAD_ADDRESS)
            if n == 0:
                if rw.can_write_eof():
                    rw.write_eof()
                await rw.drain()
                return
            data = await fr.readexactly(n)
            rw.write(data)
            await rw.drain()
            last = time.monotonic()
            stats.received += n

    tasks = {asyncio.create_task(encode()), asyncio.create_task(decode())}
    try:
        pending = tasks.copy()
        while pending:
            done, pending = await asyncio.wait(
                pending, timeout=15, return_when=asyncio.FIRST_COMPLETED
            )
            for task in done:
                task.result()
            if time.monotonic() - last > 120:
                raise TimeoutError("Idle session")
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


class Gateway:
    def __init__(self, store, digest, policy):
        self.store, self.digest, self.policy = store, digest, policy
        self.sessions = {}
        self.users = Counter()
        self.recent = {}
        self.tasks = set()
        self.stats = Traffic()

    async def start(self):
        self.server = await asyncio.start_server(
            self.handle,
            "127.0.0.1",
            0,
            ssl=tls_server(self.store.root),
            ssl_handshake_timeout=5,
            ssl_shutdown_timeout=SHUTDOWN,
        )
        self.watch = asyncio.create_task(self.guard())
        return self.server.sockets[0].getsockname()[1]

    async def guard(self):
        while True:
            await asyncio.sleep(1)
            # Recheck every live device. A database failure closes sessions.
            for task, (token, _) in list(self.sessions.items()):
                try:
                    valid = self.store.authorize(token)
                except Exception:
                    valid = False
                if not valid:
                    task.cancel()
            self.recent = {k: v for k, v in self.recent.items() if time.monotonic() - v[0] < 60}

    async def stop(self):
        self.server.close()
        await self.server.wait_closed()
        self.watch.cancel()
        tasks = list(self.tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(self.watch, *tasks, return_exceptions=True)

    async def handle(self, r, w):
        task = asyncio.current_task()
        self.tasks.add(task)
        dest = None
        admitted = False
        try:
            async with asyncio.timeout(10):
                head = await r.readexactly(65)
                if head[0] != WIRE or head[1:33].hex() != self.digest:
                    raise Failure(1)
                token = head[33:]
                auth = self.store.authorize(token)
                if not auth:
                    raise Failure(DENIED)
                did, uid = auth
                op = await r.readexactly(1)
                if op == b"P":
                    w.write(b"\0")
                    await w.drain()
                    return
                if op != b"C":
                    raise Failure(BAD_COMMAND)
                start, count = self.recent.get(did, (time.monotonic(), 0))
                if time.monotonic() - start >= 60:
                    start, count = time.monotonic(), 0
                if count >= 120:
                    raise Failure(DENIED)
                self.recent[did] = (start, count + 1)
                if self.users[uid] >= 8 or len(self.sessions) >= 48:
                    raise Failure(DENIED)
                self.sessions[task] = (token, uid)
                self.users[uid] += 1
                host, port, _ = await address(r)
                dest = await self.policy.connect(host, port)
                w.write(b"\0")
                await w.drain()
                admitted = True
            await bridge(dest, (r, w), self.stats)
        except (Failure, OSError, EOFError, ValueError) as e:
            if not admitted:
                w.write(bytes([e.code if isinstance(e, Failure) else UNREACHABLE]))
                with contextlib.suppress(OSError):
                    await w.drain()
        except asyncio.CancelledError:
            # Revocation (guard) or shutdown cancels the session. Abort rather than close
            # gracefully: the peer may be gone, and the longer F-10 shutdown would otherwise hold
            # the transport slot until it expires. A normal completion below still lingers to flush.
            for conn in (dest[1] if dest else None, w):
                if conn is not None:
                    with contextlib.suppress(Exception):
                        conn.transport.abort()
            raise
        finally:
            if task in self.sessions:
                _, uid = self.sessions.pop(task)
                self.users[uid] -= 1
                if self.users[uid] == 0:
                    del self.users[uid]
            try:
                if dest:
                    await close(dest[1])
                await close(w)
            finally:
                self.tasks.discard(task)
