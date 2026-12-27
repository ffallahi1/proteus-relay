"""Linux X11 smoke test of the frozen executable with a real proxied request."""

import http.server
import os
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


def main():
    from test_service import SPEC, free_port

    from relay.desktop import Window
    from relay.profile import provision, unlock
    from relay.store import Store, initialize

    class Origin(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"packed-client-ok")

        def log_message(self, *args):
            pass

    def xdo(*args, input=None):
        return subprocess.run(
            ["xdotool", *map(str, args)],
            input=input,
            text=True,
            capture_output=True,
            timeout=3,
            check=True,
        ).stdout.strip()

    def window(title):
        for _ in range(90):
            try:
                return xdo("search", "--onlyvisible", "--name", "^" + title + "$").splitlines()[0]
            except (subprocess.CalledProcessError, IndexError):
                time.sleep(0.1)
        raise TimeoutError(title)

    with (
        tempfile.TemporaryDirectory() as tmp,
        http.server.ThreadingHTTPServer(("127.0.0.1", 0), Origin) as origin,
    ):
        threading.Thread(target=origin.serve_forever, daemon=True).start()
        base = Path(tmp)
        state = base / "state"
        serverport = free_port()
        initialize(state, "127.0.0.1", serverport, "Packed test")
        store = Store(state)
        digest = store.stage(SPEC.read_bytes())
        store.activate(digest)
        _, bundle, code = provision(store, digest, store.add_user("Packed"), "Workstation", 1)
        localpw = unlock(bundle, code)["local_password"]
        env = os.environ | {"XDG_DATA_HOME": str(base)}
        folder = base / "ProteusRelay" / "profiles"
        folder.mkdir(parents=True)
        (folder / "Test.upclient").write_bytes(bundle)
        root = tk.Tk()
        app = Window(root, folder)
        root.update()

        def center(w):
            return (w.winfo_rootx() + w.winfo_width() // 2, w.winfo_rooty() + w.winfo_height() // 2)

        pos = center(app.connect_btn)
        off = center(app.disconnect_btn)
        port_pos = center(app.portbox)
        app.exit()
        root.mainloop()
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "relay.cli",
                "--state",
                str(state),
                "serve",
                "--admin-port",
                str(free_port()),
                "--lab-port",
                str(origin.server_port),
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            text=True,
        )
        desktop = None
        try:
            assert server.stdout.readline().startswith("Ready:")
            desktop = subprocess.Popen([ROOT / "packages" / "ProteusRelay"], env=env)
            win = window("Proteus Relay")
            xdo("windowfocus", win)
            proxy_port = free_port()
            xdo("mousemove", *port_pos, "click", 1, "key", "Home", "shift+End", "BackSpace")
            xdo("type", str(proxy_port))
            xdo("mousemove", *pos, "click", 1)
            dialog = window("Connect")
            xdo("windowfocus", dialog)
            xdo("type", "--file", "-", input=code)
            xdo("key", "Return")
            config = f'proxy = "socks5h://127.0.0.1:{proxy_port}"\nproxy-user = "relay:{localpw}"\nnoproxy = ""\n'
            url = f"http://localhost:{origin.server_port}/"

            def request():
                return subprocess.run(
                    ["curl", "--config", "-", "--silent", "--max-time", "4", url],
                    input=config,
                    capture_output=True,
                    text=True,
                )

            for _ in range(60):
                if request().stdout == "packed-client-ok":
                    break
                time.sleep(0.15)
            else:
                print("Curl exit", request().returncode, "; requested local port", proxy_port)
                raise AssertionError("Packaged client did not deliver the HTTP response")
            xdo("mousemove", *off, "click", 1)
            for _ in range(30):
                if request().returncode != 0:
                    break
                time.sleep(0.1)
            else:
                raise AssertionError("Disconnect left the listener active")
            print(
                "PASS packaged Linux executable opened, unlocked profile, authenticated with both transports, completed curl SOCKS5h HTTP request, and disconnected"
            )
        finally:
            if desktop:
                desktop.terminate()
                desktop.wait(8)
            server.terminate()
            server.wait(8)
            origin.shutdown()


if __name__ == "__main__":
    main()
