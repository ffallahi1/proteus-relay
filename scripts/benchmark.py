"""One-machine HTTP download benchmark. Run from the repository root."""

import asyncio
import hashlib
import json
import os
import statistics
import sys
import time
import unittest
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


def run():
    import test_service

    from relay.network import close

    class Benchmark(test_service.Service):
        async def test_measure(self):
            test_service.DATA = os.urandom(4 * 1024 * 1024)
            expected = hashlib.sha256(test_service.DATA).digest()

            async def once(proxy):
                t = time.perf_counter()
                if proxy:
                    r, w, code = await self.socks("localhost", self.origins["http"])
                    self.assertEqual(code, 0)
                else:
                    r, w = await asyncio.open_connection("127.0.0.1", self.origins["http"])
                connected = time.perf_counter()
                w.write(b"GET /file HTTP/1.1\r\nHost: localhost\r\n\r\n")
                await w.drain()
                await r.readuntil(b"\r\n\r\n")
                first = time.perf_counter()
                data = await r.readexactly(len(test_service.DATA))
                end = time.perf_counter()
                self.assertEqual(hashlib.sha256(data).digest(), expected)
                await close(w)
                return [1000 * (connected - t), 1000 * (first - t), 4 / (end - first)]

            import platform

            result = {
                "platform": platform.platform(),
                "python": platform.python_version(),
                "sample_MiB": 4,
                "repetitions": 7,
                "spec_sha256": self.digest,
                "metrics": ["connect_ms", "ttfb_ms", "body_MiB_per_s"],
            }
            for name, proxy in (("direct", False), ("proxy", True)):
                await once(proxy)
                result[name] = [await once(proxy) for _ in range(7)]
                result[name + "_median"] = list(map(statistics.median, zip(*result[name])))
            procs = [
                psutil.Process(self.proc.pid),
                psutil.Process(self.client.child.p.pid),
                *psutil.Process(self.proc.pid).children(),
            ]

            def rss():
                return sum(p.memory_info().rss for p in procs)

            def cpu():
                return sum(sum(p.cpu_times()[:2]) for p in procs)

            idle = rss()
            held = []
            for _ in range(8):
                _, w, code = await self.socks("localhost", self.origins["echo"])
                self.assertEqual(code, 0)
                held.append(w)
            loaded = rss()
            for w in held:
                await close(w)
            await asyncio.sleep(0.35)
            start = time.perf_counter()
            c = cpu()
            for _ in range(12):
                await once(True)
            result["server_and_sidecars"] = {
                "rss_idle_bytes": idle,
                "rss_8_sessions_bytes": loaded,
                "rss_increment_per_session_bytes": (loaded - idle) / 8,
                "cpu_percent_one_core_equivalent": 100
                * (cpu() - c)
                / (time.perf_counter() - start),
                "excludes": "client Python driver, local origin, OS, filesystem cache",
            }
            await self.stop_service()
            start = time.perf_counter()
            await self.start_service()
            await once(True)
            result["restart_to_finished_4MiB_ms"] = 1000 * (time.perf_counter() - start)
            print(json.dumps(result, indent=2))

    suite = unittest.TestSuite([Benchmark("test_measure")])
    if not unittest.TextTestRunner().run(suite).wasSuccessful():
        raise SystemExit(1)


if __name__ == "__main__":
    run()
