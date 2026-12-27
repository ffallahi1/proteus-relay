"""Drive Tk controls on an actual display, using a real supervised server."""

import subprocess
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


def main():
    from test_service import SPEC, free_port

    from relay.desktop import Window
    from relay.profile import provision
    from relay.store import Store, initialize

    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        state = path / "state"
        port = free_port()
        initialize(state, "127.0.0.1", port, "Desktop integration")
        store = Store(state)
        digest = store.stage(SPEC.read_bytes())
        store.activate(digest)
        _, bundle, code = provision(store, digest, store.add_user("Desktop user"), "Desktop lab", 1)
        inp = path / "test.upclient"
        inp.write_bytes(bundle)
        p = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "relay.cli",
                "--state",
                str(state),
                "serve",
                "--lab-port",
                str(free_port()),
                "--admin-port",
                str(free_port()),
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            assert p.stdout.readline().startswith("Ready:"), "server startup"
            root = tk.Tk()
            app = Window(root, path / "profiles")

            def wait(cond):
                limit = time.monotonic() + 15
                while not cond() and time.monotonic() < limit:
                    root.update()
                    time.sleep(0.01)
                assert cond(), app.status.get() + " " + app.detail.get()

            with (
                patch("relay.desktop.filedialog.askopenfilename", return_value=str(inp)),
                patch("relay.desktop.simpledialog.askstring", return_value=code),
            ):
                app.import_btn.invoke()
                assert len(app.profiles) == 1
                for _ in range(2):
                    app.port.set(str(free_port()))
                    app.connect_btn.invoke()
                    wait(lambda: app.status.get() == "Connected" and app.task is None)
                    with patch("relay.desktop.messagebox.showinfo") as dialog:
                        app.credentials.invoke()
                        assert "Password:" in dialog.call_args.args[1]
                    app.disconnect_btn.invoke()
                    wait(lambda: app.status.get() == "Disconnected" and app.task is None)
                with patch("relay.desktop.messagebox.askyesno", return_value=True):
                    app.forget.invoke()
                assert not app.profiles
            print(
                "PASS Linux Tk import, server selection, unlock, authenticated connect, proxy settings, disconnect, reconnect and remove"
            )
            app.exit()
            root.mainloop()
        finally:
            p.terminate()
            p.wait(10)


if __name__ == "__main__":
    main()
