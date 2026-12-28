"""Tests for the defects corrected since 0.1.0.

Each fails against the release before its correction, except the one on established sessions, which
guards the limit introduced with F-01.
"""

import asyncio
import contextlib
import hashlib
import os
import signal
import socket
import struct
import sys
import tempfile
import time
import unittest
from pathlib import Path

import psutil
import test_service as service_tests
from test_service import ROOT, SPEC, encode_host, free_port

from relay.cli import main
from relay.network import close
from relay.profile import provision
from relay.sidecar import validate
from relay.store import Store, initialize, write_private

# Windows has neither these signals nor a pseudo-terminal; there, terminate() ends a process at once.
posix = unittest.skipIf(os.name == "nt", "needs POSIX signals")


class Regressions(unittest.IsolatedAsyncioTestCase):
    # Reuse the real service fixture without inheriting its tests.
    asyncSetUp = service_tests.Service.asyncSetUp
    start_service = service_tests.Service.start_service
    stop_service = service_tests.Service.stop_service
    close_listener = service_tests.Service.close_listener
    socks = service_tests.Service.socks

    async def socks_on(self, sock, host, port):
        # SOCKS handshake over a caller-provided socket (so its buffer size can be set first).
        sock.setblocking(False)
        await asyncio.get_running_loop().sock_connect(sock, ("127.0.0.1", self.local))
        r, w = await asyncio.open_connection(sock=sock)
        w.write(b"\x05\x01\x02")
        assert await r.readexactly(2) == b"\x05\x02"
        pw = self.client.password.encode()
        w.write(b"\x01\x05relay" + bytes([len(pw)]) + pw)
        assert await r.readexactly(2) == b"\x01\x00"
        w.write(b"\x05\x01\x00" + encode_host(host) + struct.pack("!H", port))
        await w.drain()
        assert (await r.readexactly(10))[1] == 0
        return r, w

    async def flood(self, data, hold, count=64):
        held = []
        for _ in range(count):
            _, w = await asyncio.open_connection("127.0.0.1", self.public)
            w.write(data)
            if hold:
                held.append(w)
            else:
                w.close()
        return held

    async def recovered(self, seconds):
        async with asyncio.timeout(seconds):
            while True:
                with contextlib.suppress(OSError, EOFError):
                    await self.client.probe()
                    return
                await asyncio.sleep(0.5)

    async def test_f01_unauthenticated_peers_release_their_slots(self):
        for data, hold in [(b"", False), (b"", True), (b"A", False), (b"A", True)]:
            with self.subTest(data=data, hold=hold):
                held = await self.flood(data, hold)
                await self.recovered(20)
                for w in held:
                    w.close()

    async def test_f01_established_session_outlives_the_handshake_limit(self):
        r, w, code = await self.socks("localhost", self.origins["echo"])
        self.assertEqual(code, 0)
        await asyncio.sleep(12)
        w.write(b"still here")
        async with asyncio.timeout(4):
            self.assertEqual(await r.readexactly(10), b"still here")
        await close(w)

    async def test_f02_disconnect_ends_open_streams(self):
        r, w, code = await self.socks("localhost", self.origins["echo"])
        self.assertEqual(code, 0)
        async with asyncio.timeout(5):
            await self.client.stop()
        async with asyncio.timeout(2):
            with contextlib.suppress(ConnectionError):
                self.assertEqual(await r.read(), b"")
        self.assertEqual(self.client.state, "Disconnected")
        await close(w)

    async def test_f03_probes_are_not_admissions(self):
        async def admit():
            _, w, code = await self.socks("localhost", self.origins["echo"])
            await close(w)
            return code

        codes = [await admit() for _ in range(121)]
        self.assertEqual(codes, [0] * 120 + [2])
        # The admission limit holds and the keepalive still succeeds.
        await self.client.probe()

    @posix
    async def test_f07_sigterm_removes_the_live_specification(self):
        self.assertEqual(len(list(self.root.rglob("live.psf"))), 1)
        self.proc.send_signal(signal.SIGTERM)
        async with asyncio.timeout(10):
            await self.proc.wait()
        self.assertEqual(list(self.root.rglob("live.psf")), [])

    async def test_f09_announced_length_is_not_allocated(self):
        (child,) = psutil.Process(self.proc.pid).children()
        # A complete 702 client handshake, then a record header announcing 4 GiB.
        header = b"Cachet" + bytes(63) + b"\x15" + b"\xff" * 4 + bytes(64)
        held = await self.flood(header, True, count=1)
        peak, end = 0, time.monotonic() + 3
        while time.monotonic() < end:
            peak = max(peak, child.memory_info().rss)
            await asyncio.sleep(0.05)
        for w in held:
            w.close()
        self.assertLess(peak, 256 << 20)

    def _squeeze_tcp_buffers(self):
        # The loss only shows when the relay's own buffers stay full at teardown, which needs small
        # kernel buffers (the lab sets these per host). Without the privilege to set them the harness
        # cannot reproduce it, so skip; the lab suite f10.py is the authoritative reproduction.
        import subprocess

        def sysctl(key, value):
            return subprocess.run(
                ["sysctl", "-nw", f"{key}={value}"], check=True, capture_output=True, text=True
            )

        try:
            for key in ("net.ipv4.tcp_rmem", "net.ipv4.tcp_wmem"):
                original = subprocess.run(
                    ["sysctl", "-n", key], check=True, capture_output=True, text=True
                ).stdout.strip()
                self.addCleanup(sysctl, key, original)
                sysctl(key, "4096 16384 262144")
        except (OSError, subprocess.CalledProcessError):
            raise unittest.SkipTest("cannot shrink TCP buffers (needs privilege); see lab f10.py")

    async def test_f10_slow_half_closed_transfer_keeps_every_byte(self):
        # A small receive buffer and a slow reader keep the relay's buffers full at teardown; the
        # 1 s shutdown limit of 0.1.1 discarded the tail of the echoed data (baseline F-10).
        self._squeeze_tcp_buffers()
        size = 6 << 20
        payload = os.urandom(size)
        sock = socket.socket()
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 16384)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 16384)
        r, w = await self.socks_on(sock, "localhost", self.origins["echo"])
        w.write(payload)
        await w.drain()
        w.write_eof()
        got = bytearray()
        start = time.monotonic()
        async with asyncio.timeout(90):
            while len(got) < size:
                chunk = await r.read(65536)
                if not chunk:
                    break
                got += chunk
                await asyncio.sleep(max(0, len(got) / (200 << 10) - (time.monotonic() - start)))
        await close(w)
        self.assertEqual(len(got), size)
        self.assertEqual(hashlib.sha256(bytes(got)).digest(), hashlib.sha256(payload).digest())

    async def test_f12_disconnect_with_a_paused_download(self):
        # The application stops reading mid-download; Disconnect must still complete (baseline F-12).
        # A download larger than the socket buffers cannot drain to a paused reader, so 0.1.1's
        # server.wait_closed() in stop() waited forever.
        self.addCleanup(setattr, service_tests, "DATA", service_tests.DATA)
        service_tests.DATA = os.urandom(8 << 20)
        r, w, code = await self.socks("localhost", self.origins["http"])
        self.assertEqual(code, 0)
        w.write(b"GET /file HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n")
        await w.drain()
        w.transport.pause_reading()
        await asyncio.sleep(1.0)
        async with asyncio.timeout(10):
            await self.client.stop()
        self.assertEqual(self.client.state, "Disconnected")
        with contextlib.suppress(Exception):
            w.transport.abort()

    @posix
    async def test_f13_sighup_removes_the_live_specification(self):
        self.assertEqual(len(list(self.root.rglob("live.psf"))), 1)
        self.proc.send_signal(signal.SIGHUP)
        async with asyncio.timeout(10):
            await self.proc.wait()
        self.assertEqual(list(self.root.rglob("live.psf")), [])

    async def test_f14_out_of_range_identifiers_are_not_found(self):
        big = 2**63  # beyond SQLite's signed-64-bit range
        headers = {"X-Relay-Action": "1"}
        issue = await self.api.post(
            "/api/devices", json={"user_id": big, "label": "x"}, headers=headers
        )
        self.assertEqual(issue.status_code, 404)
        revoke = await self.api.delete(f"/api/devices/{big}", headers=headers)
        self.assertEqual(revoke.status_code, 404)

    async def start_cli(self):
        # The command-line client on a pseudo-terminal, because it asks for the unlock code there.
        import fcntl
        import pty
        import termios

        uid = self.store.add_user("CLI user")
        _, bundle, code = provision(self.store, self.digest, uid, "cli", 1)
        profile = Path(self.tmp.name) / "cli.upclient"
        write_private(profile, bundle)
        tmpdir = Path(self.tmp.name) / "clitmp"
        tmpdir.mkdir()
        main_module = ["-m", "relay.cli", "client", str(profile), "--port", str(free_port())]
        leader, follower = pty.openpty()
        self.addCleanup(os.close, leader)
        attrs = termios.tcgetattr(follower)
        attrs[3] &= ~termios.ECHO
        termios.tcsetattr(follower, termios.TCSANOW, attrs)
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            *main_module,
            cwd=ROOT,
            stdin=follower,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            start_new_session=True,
            preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0),
            env=os.environ | {"TMPDIR": str(tmpdir)},
        )
        self.addAsyncCleanup(self.end, proc)
        os.close(follower)
        os.set_blocking(leader, False)
        async with asyncio.timeout(20):
            prompt = b""
            while b"unlock code" not in prompt:
                try:
                    prompt += os.read(leader, 256)
                except BlockingIOError:
                    await asyncio.sleep(0.05)
            os.write(leader, code.encode() + b"\n")
            line = await proc.stdout.readline()
        self.assertTrue(line.startswith(b"SOCKS5"), line)
        self.assertEqual(len(list(tmpdir.iterdir())), 1)
        return proc, tmpdir

    async def end(self, proc):
        if proc.returncode is None:
            proc.kill()
            await proc.wait()

    @posix
    async def test_f15_client_sigterm_removes_the_decrypted_specification(self):
        # The command-line client must clean up its temporary folder on SIGTERM (baseline F-15).
        proc, tmpdir = await self.start_cli()
        proc.send_signal(signal.SIGTERM)
        async with asyncio.timeout(15):
            await proc.wait()
        self.assertEqual(list(tmpdir.iterdir()), [])

    @posix
    async def test_f22_nohup_keeps_server_and_client_running(self):
        # nohup starts a program with SIGHUP ignored. 0.1.2 installed its handler all the same, so
        # server and client ended with the terminal.
        self.addCleanup(signal.signal, signal.SIGHUP, signal.signal(signal.SIGHUP, signal.SIG_IGN))
        await self.stop_service()
        await self.start_service()
        proc, tmpdir = await self.start_cli()
        self.proc.send_signal(signal.SIGHUP)
        proc.send_signal(signal.SIGHUP)
        await asyncio.sleep(2)
        self.assertEqual((self.proc.returncode, proc.returncode), (None, None))
        await self.client.probe()
        proc.send_signal(signal.SIGTERM)
        async with asyncio.timeout(15):
            await proc.wait()
        self.assertEqual(list(tmpdir.iterdir()), [])

    async def test_f23_connected_client_keeps_no_decrypted_specification(self):
        # Nothing can be left behind by a killed process or a sign-out if nothing is there.
        self.assertEqual(self.client.state, "Connected")
        self.assertEqual(list(Path(self.client.tmp.name).iterdir()), [])
        r, w, code = await self.socks("localhost", self.origins["echo"])
        self.assertEqual(code, 0)
        w.write(b"still works")
        self.assertEqual(await r.readexactly(11), b"still works")
        await close(w)


class Specifications(unittest.TestCase):
    def test_f05_specification_must_encrypt_the_user_data(self):
        with tempfile.TemporaryDirectory() as d:
            store = Store(Path(d) / "state")
            initialize(store.root, "127.0.0.1", 8443, "Lab")
            for spec in sorted(SPEC.parent.glob("*.psf")):
                main(["--state", str(store.root), "stage", str(spec)])
            good = SPEC.read_text()
            head, crypto = good.split("@SEGMENT.CRYPTO")
            path = Path(d) / "open.psf"
            for text in (
                head,  # no encryption section
                head + "// @SEGMENT.CRYPTO" + crypto.replace("\n", " "),  # only in a comment
                good.replace("PTEXT : payload", "PTEXT : type").replace(
                    "CTEXT : payload", "CTEXT : type"
                ),  # encrypts something else
            ):
                path.write_text(text)
                validate(path)  # Proteus itself accepts it
                with self.assertRaisesRegex(ValueError, "does not encrypt"):
                    main(["--state", str(store.root), "stage", str(path)])
            with store.db() as db:  # only the three good ones
                self.assertEqual(db.execute("SELECT count(*) FROM specs").fetchone()[0], 3)


if __name__ == "__main__":
    unittest.main()
