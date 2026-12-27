"""Exercise the shipped dashboard JavaScript in a local Chromium browser."""

import base64
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]


def main():
    from test_service import SPEC, free_port

    from relay.profile import unlock
    from relay.store import Store, initialize

    with tempfile.TemporaryDirectory() as d:
        root = Path(d) / "state"
        admin = free_port()
        pw = initialize(root, "127.0.0.1", free_port(), "Dashboard verification")
        s = Store(root)
        s.activate(s.stage(SPEC.read_bytes()))
        p = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "relay.cli",
                "--state",
                str(root),
                "serve",
                "--admin-port",
                str(admin),
                "--lab-port",
                str(free_port()),
            ],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            text=True,
        )
        try:
            assert p.stdout.readline().startswith("Ready:")
            # Chromium accepts exactly the ephemeral test server's SPKI for this browser instance.
            import hashlib

            from cryptography import x509
            from cryptography.hazmat.primitives import serialization

            cert = x509.load_pem_x509_certificate((root / "server.pem").read_bytes())
            key = cert.public_key().public_bytes(
                serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            spki = base64.b64encode(hashlib.sha256(key).digest()).decode()
            with sync_playwright() as engine:
                browser = engine.chromium.launch(
                    executable_path=os.environ.get("CHROMIUM") or shutil.which("chromium"),
                    args=[
                        "--ignore-certificate-errors-spki-list=" + spki,
                        "--disable-dev-shm-usage",
                    ],
                )
                page = browser.new_page(
                    http_credentials={"username": "admin", "password": pw["admin"]}
                )
                page.goto(f"https://127.0.0.1:{admin}/")
                page.locator("#status").filter(has_text="Dashboard verification").wait_for()
                page.get_by_label("User name", exact=True).fill("Test customer")
                page.get_by_role("button", name="Add user").click()
                page.locator("select option", has_text="Test customer").wait_for(state="attached")
                page.get_by_label("Device name").fill("Test notebook")
                with page.expect_download() as download:
                    page.get_by_role("button", name="Issue profile").click()
                path = Path(d) / "export.upclient"
                download.value.save_as(path)
                notice = page.locator("#notice").inner_text()
                code = notice.splitlines()[0].split(": ")[-1]
                assert unlock(path.read_bytes(), code)["wire"] == 1
                page.on("dialog", lambda dialog: dialog.accept())
                page.get_by_role("button", name="Revoke").click()
                page.get_by_text("Revoked", exact=True).wait_for()
                browser.close()
            print(
                "PASS Chromium HTTPS sign-in, status, create user, encrypted device download, verify profile, revocation"
            )
        finally:
            p.terminate()
            p.wait(10)


if __name__ == "__main__":
    main()
