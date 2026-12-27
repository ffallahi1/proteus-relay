import asyncio
import contextlib
import hashlib
import os
import signal
import ssl
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk

from . import VERSION
from .client import Client
from .network import Failure
from .profile import MAX_BUNDLE, unlock
from .store import write_private


def config_dir():
    base = os.environ.get("LOCALAPPDATA") if os.name == "nt" else os.environ.get("XDG_DATA_HOME")
    return Path(base or Path.home() / ".local" / "share") / "ProteusRelay" / "profiles"


def message(exc):
    if isinstance(exc, ssl.SSLCertVerificationError):
        return "Server identity verification failed. Check the date and contact your administrator."
    if isinstance(exc, Failure):
        return "Access was refused. Ask the administrator to check your device and its expiry."
    if isinstance(exc, TimeoutError):
        return "The server did not respond in time. Check the connection and try again."
    if isinstance(exc, OSError) and getattr(exc, "errno", None) in (48, 98, 10048):
        return "The local port is in use. Choose another port."
    if isinstance(exc, ValueError):
        return str(exc)
    return (
        "The connection failed. Check that the server is running and that your profile is current."
    )


class Window:
    def __init__(self, root, folder=None):
        self.root = root
        self.folder = Path(folder or config_dir())
        self.folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.loop = asyncio.new_event_loop()
        self.client = None
        self.task = None
        self.closing = False
        self.last_probe = 0.0
        self.root.title("Proteus Relay")
        self.root.minsize(540, 500)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=("Inter", 10), background="#edf3f2", foreground="#193736")
        style.configure("Title.TLabel", font=("Inter", 22, "bold"))
        style.configure("State.TLabel", font=("Inter", 15, "bold"), foreground="#116957")
        style.configure("TButton", padding=(12, 7))
        style.configure("Primary.TButton", background="#185f53", foreground="white")
        style.map("Primary.TButton", background=[("active", "#174e45"), ("disabled", "#b9c9c5")])
        f = ttk.Frame(root, padding=24)
        f.pack(fill="both", expand=True)
        f.columnconfigure(0, weight=1)
        ttk.Label(f, text="Proteus Relay", style="Title.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(f, text=f"v{VERSION} · Research prototype").grid(row=0, column=1, sticky="e")
        ttk.Label(f, text="Server profile").grid(row=1, column=0, sticky="w", pady=(22, 2))
        self.selected = tk.StringVar()
        self.servers = ttk.Combobox(f, textvariable=self.selected, state="readonly", width=36)
        self.servers.grid(row=2, column=0, sticky="ew")
        self.import_btn = ttk.Button(f, text="Import profile…", command=self.import_file)
        self.import_btn.grid(row=2, column=1, padx=(10, 0))
        self.port = tk.StringVar(value="1080")
        settings = ttk.Frame(f)
        settings.grid(row=3, columnspan=2, sticky="w", pady=(15, 5))
        ttk.Label(settings, text="Local port").pack(side="left")
        self.portbox = ttk.Entry(settings, textvariable=self.port, width=7)
        self.portbox.pack(side="left", padx=(8, 16))
        self.single = tk.BooleanVar()
        self.check = ttk.Checkbutton(
            settings,
            text="Allow all apps on this computer without a password",
            variable=self.single,
        )
        self.check.pack(side="left")
        self.status = tk.StringVar(value="Disconnected")
        self.detail = tk.StringVar(
            value="Import the encrypted device profile from your administrator."
        )
        self.stats = tk.StringVar(value="Sent 0 B   ·   Received 0 B")
        ttk.Label(f, textvariable=self.status, style="State.TLabel").grid(
            row=4, columnspan=2, sticky="w", pady=(18, 3)
        )
        ttk.Label(f, textvariable=self.detail, wraplength=500, justify="left").grid(
            row=5, columnspan=2, sticky="w"
        )
        actions = ttk.Frame(f)
        actions.grid(row=6, columnspan=2, sticky="w", pady=12)
        self.connect_btn = ttk.Button(
            actions, text="Connect", style="Primary.TButton", command=self.connect
        )
        self.disconnect_btn = ttk.Button(
            actions, text="Disconnect", command=lambda: self.schedule(self.disconnect())
        )
        self.credentials = ttk.Button(actions, text="Proxy details", command=self.show_details)
        for b in (self.connect_btn, self.disconnect_btn, self.credentials):
            b.pack(side="left", padx=(0, 7))
        ttk.Label(f, textvariable=self.stats).grid(row=7, columnspan=2, sticky="w")
        ttk.Separator(f).grid(row=8, columnspan=2, sticky="ew", pady=14)
        ttk.Label(
            f,
            text="Only applications configured for this SOCKS5 proxy send TCP traffic through the server. Choose remote DNS in each application. Other apps and UDP keep their normal routes.",
            wraplength=500,
            justify="left",
        ).grid(row=9, columnspan=2, sticky="w")
        self.forget = ttk.Button(f, text="Remove profile", command=self.remove)
        self.forget.grid(row=10, columnspan=2, sticky="w", pady=(14, 0))
        self.reload()
        self.root.protocol("WM_DELETE_WINDOW", self.exit)
        self.root.after(20, self.tick)

    def reload(self):
        self.profiles = {p.stem: p for p in sorted(self.folder.glob("*.upclient"))}
        self.servers["values"] = list(self.profiles)
        if self.selected.get() not in self.profiles:
            self.selected.set(next(iter(self.profiles), ""))
        self.buttons()

    def buttons(self):
        busy = self.task is not None
        online = self.client is not None and self.client.state == "Connected"
        for b, enabled in [
            (self.connect_btn, bool(self.selected.get()) and not busy and not online),
            (self.import_btn, not busy and not online),
            (self.forget, not busy and not online and bool(self.profiles)),
            (self.disconnect_btn, online and not busy),
            (self.credentials, online and not busy),
            (self.check, not busy and not online),
            (self.portbox, not busy and not online),
        ]:
            b.state(["!disabled" if enabled else "disabled"])
        self.servers.configure(state="disabled" if busy or online else "readonly")

    def import_file(self):
        path = filedialog.askopenfilename(filetypes=[("Relay device profile", "*.upclient")])
        if not path:
            return
        try:
            with open(path, "rb") as f:
                data = f.read(MAX_BUNDLE + 1)
            code = simpledialog.askstring(
                "Unlock profile", "Unlock code from your administrator", show="*", parent=self.root
            )
            if not code:
                return
            profile = unlock(data, code)
            label = "".join(c if c.isalnum() or c in " -" else "_" for c in str(profile["name"]))[
                :45
            ]
            name = f"{label} - {hashlib.sha256(data).hexdigest()[:10]}"
            dest = self.folder / (name + ".upclient")
            if not dest.exists():
                write_private(dest, data)
            self.reload()
            self.selected.set(name)
            self.detail.set("Profile imported. Select Connect to start.")
        except (ValueError, OSError) as e:
            messagebox.showerror("Import profile", message(e), parent=self.root)

    def remove(self):
        if self.selected.get() and messagebox.askyesno(
            "Remove profile", "Remove this saved profile from this computer?", parent=self.root
        ):
            self.profiles[self.selected.get()].unlink(missing_ok=True)
            self.reload()
            self.detail.set(
                "Saved profile removed. The administrator can revoke the device separately."
            )

    def connect(self):
        code = simpledialog.askstring("Connect", "Profile unlock code", show="*", parent=self.root)
        if not code:
            return
        try:
            try:
                port = int(self.port.get())
            except ValueError:
                # int() of a non-number otherwise surfaced its internal message (baseline F-19).
                raise ValueError("Choose a port between 1 and 65535.") from None
            if not 1 <= port <= 65535:
                raise ValueError("Choose a port between 1 and 65535.")
            with self.profiles[self.selected.get()].open("rb") as f:
                data = f.read(MAX_BUNDLE + 1)
            profile = unlock(data, code)
        except (ValueError, OSError) as e:
            self.detail.set(message(e))
            return
        self.schedule(self.connect_to(profile, port, self.single.get()))

    async def connect_to(self, profile, port, single=False):
        self.client = Client(profile, single)
        self.status.set("Connecting")
        self.detail.set("Verifying the server and device…")
        bound = await self.client.start(port)
        self.status.set("Connected")
        self.detail.set(f"{profile['name']} · SOCKS5 at 127.0.0.1:{bound}")
        self.last_probe = time.monotonic()

    async def disconnect(self):
        if self.client:
            await self.client.stop()
        self.client = None
        self.status.set("Disconnected")
        self.detail.set("Local proxy stopped.")

    def show_details(self):
        if self.client:
            details = (
                "No password required on this computer."
                if self.client.allow_local
                else "User: relay\nPassword: " + self.client.password
            )
            messagebox.showinfo(
                "Application proxy settings",
                f"SOCKS5 · 127.0.0.1 · port {self.port.get()}\nRemote DNS: on\n" + details,
                parent=self.root,
            )

    def schedule(self, coro):
        self.task = self.loop.create_task(coro)
        self.buttons()

    def tick(self):
        self.loop.call_soon(self.loop.stop)
        self.loop.run_forever()
        if self.task and self.task.done():
            try:
                self.task.result()
            except asyncio.CancelledError:
                pass
            except Exception as e:
                self.detail.set(message(e))
                self.status.set("Connection error")
                if self.client and self.client.state == "Connected":
                    self.task = self.loop.create_task(self.client.stop())
                    self.root.after(20, self.tick)
                    return
            self.task = None
            self.buttons()
        if self.closing and not self.task:
            if self.client:
                self.schedule(self.disconnect())
            else:
                self.loop.close()
                self.root.destroy()
                return
        if self.client and self.client.state == "Connected":
            stats = self.client.stats
            self.stats.set(f"Sent {stats.sent:,} B   ·   Received {stats.received:,} B")
            if not self.task and time.monotonic() - self.last_probe >= 20 and not self.closing:
                self.last_probe = time.monotonic()
                self.task = self.loop.create_task(self.client.probe())
        self.root.after(20, self.tick)

    def exit(self):
        self.closing = True
        if self.task:
            self.task.cancel()


def main():
    root = tk.Tk()
    window = Window(root)
    # A logout or shutdown sends SIGTERM (and SIGHUP). Route it through the normal close path so the
    # session is torn down and the decrypted specification is removed (baseline F-15); tick() then
    # disconnects and destroys the window. A SIGHUP that `nohup` made ignored stays ignored (F-22).
    for sig in (signal.SIGTERM, getattr(signal, "SIGHUP", None)):
        if sig is not None and signal.getsignal(sig) is not signal.SIG_IGN:
            with contextlib.suppress(ValueError, OSError, AttributeError):
                signal.signal(sig, lambda *_: root.after(0, window.exit))
    root.mainloop()


if __name__ == "__main__":
    main()
