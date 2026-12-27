import asyncio
import random
import socket
import unittest
from unittest.mock import patch

import test_service as service_tests
from test_service import echo, encode_host

from relay.network import Failure, Policy, address, close


class Boundaries(unittest.IsolatedAsyncioTestCase):
    async def test_rebinding_mixed_results_are_rejected(self):
        infos = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", (host, 443))
            for host in ("8.8.8.8", "127.0.0.1")
        ]
        with (
            patch.object(asyncio.get_running_loop(), "getaddrinfo", return_value=infos),
            self.assertRaises(Failure),
        ):
            await Policy("192.0.2.1").connect("allowed.invalid", 443)

    async def test_address_decoding_and_truncation(self):
        for name in ("127.0.0.1", "::1", "service.invalid"):
            r = asyncio.StreamReader()
            packet = encode_host(name) + bytes.fromhex("01bb")
            r.feed_data(packet)
            r.feed_eof()
            self.assertEqual(await address(r), (name, 443, packet))
        rng = random.Random(49)
        for _ in range(300):
            r = asyncio.StreamReader()
            r.feed_data(rng.randbytes(rng.randrange(0, 44)))
            r.feed_eof()
            try:
                await address(r)
            except (Failure, EOFError):
                pass

    async def test_ipv6_egress_and_lab_policy(self):
        try:
            origin = await asyncio.start_server(echo, "::1", 0)
        except OSError as exc:
            self.skipTest(str(exc))
        try:
            port = origin.sockets[0].getsockname()[1]
            r, w = await Policy("127.0.0.1", [port]).connect("::1", port)
            w.write(b"v6")
            self.assertEqual(await r.readexactly(2), b"v6")
            await close(w)
        finally:
            origin.close()
            await origin.wait_closed()


class Controls(unittest.IsolatedAsyncioTestCase):
    # Reuse the real service fixture without inheriting its tests.
    asyncSetUp = service_tests.Service.asyncSetUp
    start_service = service_tests.Service.start_service
    stop_service = service_tests.Service.stop_service
    close_listener = service_tests.Service.close_listener
    socks = service_tests.Service.socks

    async def test_account_session_limit_and_other_user(self):
        held = []
        try:
            for _ in range(8):
                _, w, code = await self.socks("localhost", self.origins["echo"])
                self.assertEqual(code, 0)
                held.append(w)
            _, w, code = await self.socks("localhost", self.origins["echo"])
            self.assertEqual(code, 2)
            await close(w)
            from relay.client import Client
            from relay.profile import provision, unlock

            second = self.store.add_user("Second account")
            _, bundle, key = provision(self.store, self.digest, second, "Other", 1)
            other = Client(unlock(bundle, key))
            await other.start(0)
            await other.stop()
        finally:
            for w in held:
                await close(w)

    async def test_malformed_record_and_bad_local_password(self):
        r, w = await self.client.dial()
        w.write(
            self.client.preface
            + b"C"
            + encode_host("127.0.0.1")
            + self.origins["echo"].to_bytes(2, "big")
        )
        self.assertEqual(await r.readexactly(1), b"\0")
        w.write(b"\xff\xff")
        async with asyncio.timeout(4):
            self.assertEqual(await r.read(), b"")
        await close(w)
        r, w = await asyncio.open_connection("127.0.0.1", self.local)
        w.write(b"\x05\x01\x02")
        self.assertEqual(await r.readexactly(2), b"\x05\x02")
        w.write(b"\x01\x05relay\x03bad")
        self.assertEqual(await r.readexactly(2), b"\x01\x01")
        await close(w)

    async def test_db_failure_drops_sessions(self):
        r, w, code = await self.socks("localhost", self.origins["echo"])
        self.assertEqual(code, 0)
        gone = self.root / "moved.db"
        self.store.path.rename(gone)
        try:
            async with asyncio.timeout(4):
                self.assertEqual(await r.read(), b"")
        finally:
            gone.rename(self.store.path)
            await close(w)

    async def test_remote_dns_stays_at_server(self):
        lookup = asyncio.get_running_loop().getaddrinfo

        async def deny_dns(host, *args, **kwargs):
            if host == "localhost":
                raise AssertionError("Client performed target DNS lookup")
            return await lookup(host, *args, **kwargs)

        with patch.object(asyncio.get_running_loop(), "getaddrinfo", deny_dns):
            r, w, code = await self.socks("localhost", self.origins["echo"])
            self.assertEqual(code, 0)
            w.write(b"dns")
            self.assertEqual(await r.readexactly(3), b"dns")
            await close(w)
