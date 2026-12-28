import asyncio
import contextlib
import ipaddress
import os
import re
import subprocess
import sys
from pathlib import Path

from .profile import MAX_SPEC


def executable():
    name = "proteus.exe" if os.name == "nt" else "proteus"
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return Path(os.environ.get("RELAY_PROTEUS", root / "bin" / name)).resolve()


def validate(path):
    if not 0 < path.stat().st_size <= MAX_SPEC:
        raise ValueError("Specification size outside supported range")
    try:
        subprocess.run(
            [executable(), "--log-level", "off", "check", path, "--num-bytes", "65536"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=15,
            check=True,
            # CREATE_NO_WINDOW (0 off Windows): the console transport otherwise opens a window
            # when the windowed desktop app launches it (baseline F-17).
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            env=os.environ | {"TOKIO_WORKER_THREADS": "2"},
        )
    except (subprocess.SubprocessError, OSError) as e:
        raise ValueError("Proteus could not verify this specification") from e


def encrypts_payload(body):
    """Whether Proteus encrypts every field that carries user data (baseline F-05).

    Proteus also runs a specification without that. UPGen writes none, but a file made by hand
    would send the inner TLS session without its outer protection.
    """
    text = re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*', "", body.decode("utf-8", "replace"))
    payload = re.findall(
        r"FORMAT\s*:\s*([-\w]+)\s*;\s*FIELD\s*:\s*([-\w]+)\s*;\s*SEMANTIC\s*:\s*PAYLOAD\b", text
    )
    encrypted = {
        (name, field)
        for name, fields in re.findall(
            r"ENCRYPT\s*([-\w]+)\s+FROM\s*[-\w]+((?:[\s,]*{[^}]*})+)", text
        )
        for field in re.findall(r"PTEXT\s*:\s*([-\w]+)", fields)
    }
    return bool(payload) and encrypted.issuperset(payload)


def endpoint(host, port):
    ip = ipaddress.ip_address(host)
    return f"[{ip}]:{port}" if ip.version == 6 else f"{ip}:{port}"


class Sidecar:
    async def start(self, role, psf, listen, connect):
        self.p = await asyncio.create_subprocess_exec(
            executable(),
            "--log-level",
            "off",
            "fixed",
            role,
            psf,
            "--listen",
            listen,
            "--connect",
            connect,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL,
            # CREATE_NO_WINDOW (0 off Windows): keep the console transport from opening a window
            # on Connect under the windowed desktop app (baseline F-17).
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            env=os.environ | {"TOKIO_WORKER_THREADS": "2"},
        )
        try:
            async with asyncio.timeout(8):
                line = (await self.p.stdout.readline()).decode().strip()
            if not line.startswith("READY "):
                raise RuntimeError("Proteus failed to start")
            return int(line.rsplit(":", 1)[1])
        except BaseException:
            await self.stop()
            raise

    async def stop(self):
        if self.p.returncode is None:
            self.p.stdin.close()
            try:
                async with asyncio.timeout(2):
                    await self.p.wait()
            except TimeoutError:
                with contextlib.suppress(ProcessLookupError):
                    self.p.kill()
                await self.p.wait()
