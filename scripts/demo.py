"""Temporary local demo with an HTTP origin, fresh credentials, and an encrypted profile."""

import argparse
import http.server
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    from relay.profile import provision
    from relay.sidecar import validate
    from relay.store import Store, initialize, write_private

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--psf", type=Path, default=ROOT / "tests" / "fixtures" / "candidate-702.psf"
    )
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--admin-port", type=int, default=9443)
    args = parser.parse_args()

    class LocalPage(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            data = b"Your application reached the local test page through Proteus Relay.\n"
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):
            pass

    with (
        tempfile.TemporaryDirectory(prefix="relay-demo-") as temp,
        http.server.ThreadingHTTPServer(("127.0.0.1", 0), LocalPage) as origin,
    ):
        validate(args.psf)
        root = Path(temp) / "state"
        staff = initialize(root, "127.0.0.1", args.port, "Local demo")
        s = Store(root)
        digest = s.stage(args.psf.read_bytes())
        s.activate(digest)
        _, file, code = provision(s, digest, s.add_user("Demo user"), "Test desktop", 1)
        path = Path(temp) / "Local-demo.upclient"
        write_private(path, file)
        threading.Thread(target=origin.serve_forever, daemon=True).start()
        cmd = [
            sys.executable,
            "-m",
            "relay.cli",
            "--state",
            str(root),
            "serve",
            "--lab-port",
            str(origin.server_port),
            "--admin-port",
            str(args.admin_port),
        ]
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, text=True)
        try:
            if not p.stdout.readline().startswith("Ready:"):
                raise RuntimeError("Demo service could not start")
            print(
                f"Profile file: {path}\nUnlock code: {code}\nManagement: https://127.0.0.1:{args.admin_port}\n"
                f"Certificate: {root / 'server.pem'}\nAdmin password: {staff['admin']}\n"
                f"Local test URL: http://localhost:{origin.server_port}/\nKeep this terminal open. Ctrl+C ends the demo.",
                flush=True,
            )
            p.wait()
        except KeyboardInterrupt:
            pass
        finally:
            if p.poll() is None:
                p.terminate()
            p.wait(10)
            origin.shutdown()


if __name__ == "__main__":
    main()
