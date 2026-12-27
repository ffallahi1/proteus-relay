"""Verify the unmodified upstream binaries using only loopback peers."""

import argparse
import concurrent.futures
import hashlib
import os
import socket
import socketserver
import struct
import subprocess
import threading
import time
from contextlib import ExitStack, closing
from pathlib import Path


class Echo(socketserver.BaseRequestHandler):
    def handle(self):
        while data := self.request.recv(65536):
            self.request.sendall(data)


def port():
    with closing(socket.socket()) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def read(sock, n):
    data = bytearray()
    while len(data) < n:
        piece = sock.recv(n - len(data))
        if not piece:
            raise EOFError("peer closed early")
        data.extend(piece)
    return bytes(data)


def wait(port_number, process):
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError("runtime exited before listening")
        try:
            with socket.create_connection(("127.0.0.1", port_number), 0.1):
                return
        except OSError:
            time.sleep(0.05)
    raise TimeoutError("listener")


def retire(proc):
    proc.terminate()
    proc.wait(timeout=5)


def verify(binary, spec):
    subprocess.run(
        [binary, "--log-level", "off", "check", spec, "--num-bytes", "65536"],
        timeout=25,
        check=True,
        stderr=subprocess.DEVNULL,
    )
    with ExitStack() as stack:
        endpoint = stack.enter_context(socketserver.ThreadingTCPServer(("127.0.0.1", 0), Echo))
        threading.Thread(target=endpoint.serve_forever, daemon=True).start()
        stack.callback(endpoint.shutdown)
        server = port()
        client = port()
        for role, listen, flags in [
            ("server", server, []),
            ("client", client, ["--connect", f"127.0.0.1:{server}", "--mode", "stream"]),
        ]:
            p = subprocess.Popen(
                [
                    binary,
                    "--log-level",
                    "off",
                    role,
                    spec,
                    "--listen",
                    f"127.0.0.1:{listen}",
                    *flags,
                ],
                stderr=subprocess.DEVNULL,
            )
            stack.callback(retire, p)
            wait(listen, p)

        def exchange(_):
            with socket.create_connection(("127.0.0.1", client), 8) as s:
                s.sendall(b"\x05\x01\x00")
                assert read(s, 2) == b"\x05\x00"
                s.sendall(
                    b"\x05\x01\x00\x01\x7f\x00\x00\x01"
                    + struct.pack("!H", endpoint.server_address[1])
                )
                assert read(s, 10)[:2] == b"\x05\x00"
                payload = os.urandom(65536)
                s.sendall(payload)
                assert read(s, len(payload)) == payload

        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            list(pool.map(exchange, range(4)))
    digest = hashlib.sha256(Path(spec).read_bytes()).hexdigest()
    print(f"PASS {Path(spec).name} {digest} check=65536 network=4x65536 echo bytes", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("binary")
    ap.add_argument("specs", nargs="+")
    args = ap.parse_args()
    for spec in args.specs:
        verify(args.binary, spec)
