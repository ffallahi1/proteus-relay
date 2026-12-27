import base64
import io
import ipaddress
import json
import secrets
import ssl
import zipfile

import pyzipper

from . import WIRE
from .store import pin

MAX_SPEC = 128 * 1024
MAX_BUNDLE = 256 * 1024


def seal(profile):
    password = secrets.token_urlsafe(24)
    buf = io.BytesIO()
    with pyzipper.AESZipFile(
        buf, "w", compression=pyzipper.ZIP_STORED, encryption=pyzipper.WZ_AES
    ) as z:
        z.setpassword(password.encode())
        z.setencryption(pyzipper.WZ_AES, nbits=256)
        z.writestr("profile.json", json.dumps(profile).encode())
    return buf.getvalue(), password


def unlock(data, password):
    if len(data) > MAX_BUNDLE or not 1 <= len(password) <= 128:
        raise ValueError("Invalid profile size or unlock code")
    try:
        with pyzipper.AESZipFile(io.BytesIO(data)) as z:
            items = z.infolist()
            if (
                len(items) != 1
                or items[0].filename != "profile.json"
                or items[0].file_size > MAX_BUNDLE
                or not getattr(items[0], "wz_aes_strength", 0) == 3
                or items[0].compress_type != zipfile.ZIP_STORED
            ):
                raise ValueError("Invalid archive")
            p = json.loads(z.read(items[0], pwd=password.encode()))
        if p["wire"] != WIRE:
            raise ValueError("Incompatible profile version")
        ipaddress.ip_address(p["endpoint"])
        if not isinstance(p["port"], int) or not 1 <= p["port"] <= 65535:
            raise ValueError("Invalid endpoint")
        spec = base64.b64decode(p["spec"], validate=True)
        if (
            not 0 < len(spec) <= MAX_SPEC
            or pin(spec) != p["digest"]
            or len(bytes.fromhex(p["token"])) != 32
        ):
            raise ValueError("Invalid profile contents")
        if (
            not isinstance(p["local_password"], str)
            or not 16 <= len(p["local_password"]) <= 100
            or not p["local_password"].isascii()
        ):
            raise ValueError("Invalid local password")
        tls_client(p["cert"])
        return p
    except Exception as e:
        raise ValueError("Profile is damaged, incompatible, or the unlock code is incorrect") from e


def tls_client(cert):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
    ctx.load_verify_locations(cadata=cert)
    return ctx


def tls_server(root):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_3
    ctx.num_tickets = 0
    ctx.load_cert_chain(root / "server.pem", root / "server.key")
    return ctx


def provision(store, active, uid, label, days):
    cfg = store.settings()
    spec = store.spec(active)
    cert = (store.root / "server.pem").read_text()
    did, token, expiry = store.issue(uid, label, days)
    try:
        bundle, code = seal(
            {k: cfg[k] for k in ("name", "endpoint", "port")}
            | {
                "local_password": secrets.token_urlsafe(18),
                "wire": WIRE,
                "device": did,
                "expires": expiry,
                "token": token.hex(),
                "digest": active,
                "spec": base64.b64encode(spec).decode(),
                "cert": cert,
            }
        )
    except Exception:
        store.revoke(did)
        raise
    return did, bundle, code
