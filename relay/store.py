import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

SCHEMA = """
CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE staff(name TEXT PRIMARY KEY,salt BLOB NOT NULL,verifier BLOB NOT NULL);
CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE devices(id INTEGER PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id),
 label TEXT NOT NULL, token_hash BLOB NOT NULL UNIQUE, expires INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0);
CREATE TABLE specs(digest TEXT PRIMARY KEY, body BLOB NOT NULL, added INTEGER NOT NULL);
CREATE TABLE audit(id INTEGER PRIMARY KEY, at INTEGER NOT NULL, actor TEXT NOT NULL,event TEXT NOT NULL,object_id TEXT NOT NULL);
PRAGMA user_version=1;
"""


def now():
    return int(time.time())


def pin(data):
    return hashlib.sha256(data).hexdigest()


def audit(db, actor, event, obj):
    db.execute(
        "INSERT INTO audit(at,actor,event,object_id) VALUES(?,?,?,?)",
        (now(), actor, event, str(obj)),
    )


def verifier(password, salt):
    return hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024)


class Store:
    def __init__(self, root):
        self.root = Path(root)
        self.path = self.root / "relay.sqlite3"

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=3)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            if db.execute("PRAGMA user_version").fetchone()[0] == 1:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    if db.execute("PRAGMA user_version").fetchone()[0] == 1:
                        db.execute(
                            "CREATE TABLE nodes(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, endpoint TEXT NOT NULL, port INTEGER NOT NULL)"
                        )
                        db.execute("PRAGMA user_version=2")
            if db.execute("PRAGMA user_version").fetchone()[0] != 2:
                raise ValueError("Unsupported database schema")
            with db:
                yield db

    def settings(self):
        with self.db() as db:
            return {k: json.loads(v) for k, v in db.execute("SELECT key,value FROM settings")}

    def authorize(self, token):
        with self.db() as db:
            row = db.execute(
                "SELECT id,user_id FROM devices WHERE token_hash=? AND revoked=0 AND expires>?",
                (hashlib.sha256(token).digest(), now()),
            ).fetchone()
            return tuple(row) if row else None

    def valid_staff(self, name, password):
        if name not in {"admin", "observer"} or len(password) > 256:
            return False
        with self.db() as db:
            row = db.execute("SELECT salt,verifier FROM staff WHERE name=?", (name,)).fetchone()
        return bool(row and hmac.compare_digest(row[1], verifier(password, row[0])))

    def reset_staff(self, role):
        if role not in {"admin", "observer"}:
            raise ValueError("Unknown role")
        pw = secrets.token_urlsafe(24)
        salt = secrets.token_bytes(16)
        hashed = verifier(pw, salt)
        with self.db() as db:
            db.execute("UPDATE staff SET salt=?,verifier=? WHERE name=?", (salt, hashed, role))
            audit(db, "operator", "staff.reset", role)
        return pw

    def add_user(self, name):
        with self.db() as db:
            uid = db.execute("INSERT INTO users(name) VALUES(?)", (name,)).lastrowid
            audit(db, "admin", "user.create", uid)
            return uid

    def issue(self, uid, label, days):
        token = secrets.token_bytes(32)
        expires = now() + days * 86400
        with self.db() as db:
            did = db.execute(
                "INSERT INTO devices(user_id,label,token_hash,expires) VALUES(?,?,?,?)",
                (uid, label, hashlib.sha256(token).digest(), expires),
            ).lastrowid
            audit(db, "admin", "device.issue", did)
        return did, token, expires

    def revoke(self, did):
        with self.db() as db:
            found = db.execute(
                "UPDATE devices SET revoked=1 WHERE id=? AND revoked=0", (did,)
            ).rowcount
            if found:
                audit(db, "admin", "device.revoke", did)
            return bool(db.execute("SELECT 1 FROM devices WHERE id=?", (did,)).fetchone())

    def stage(self, data):
        digest = pin(data)
        with self.db() as db:
            db.execute("INSERT OR IGNORE INTO specs VALUES(?,?,?)", (digest, data, now()))
            audit(db, "operator", "spec.stage", digest)
        return digest

    def activate(self, digest):
        with self.db() as db:
            if not db.execute("SELECT 1 FROM specs WHERE digest=?", (digest,)).fetchone():
                raise ValueError("Unknown specification")
            db.execute("INSERT OR REPLACE INTO settings VALUES('active',?)", (json.dumps(digest),))
            audit(db, "operator", "spec.select", digest)

    def spec(self, digest):
        with self.db() as db:
            row = db.execute("SELECT body FROM specs WHERE digest=?", (digest,)).fetchone()
        if not row or pin(row[0]) != digest:
            raise ValueError("Missing or damaged specification")
        return row[0]


def write_private(path, data):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
        f.write(data)


def make_cert(root):
    # A dedicated self-signed leaf is the sole trust anchor in a device profile.
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "relay.internal")])
    start = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(start - timedelta(minutes=5))
        .not_valid_after(start + timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName(
                [
                    x509.DNSName("relay.internal"),
                    x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
                    x509.DNSName("localhost"),
                ]
            ),
            False,
        )
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
        .add_extension(
            x509.KeyUsage(True, False, False, False, False, False, False, False, False), True
        )
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), False)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(key.public_key()), False)
        .sign(key, hashes.SHA256())
    )
    write_private(root / "server.pem", cert.public_bytes(serialization.Encoding.PEM))
    write_private(
        root / "server.key",
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ),
    )


def initialize(root, endpoint, port, name):
    # Publish a new directory only after generating all secrets and committing the schema.
    import shutil
    import tempfile

    root = Path(root).resolve()
    ipaddress.ip_address(endpoint)
    if not 1 <= port <= 65535 or not 1 <= len(name) <= 80:
        raise ValueError("Invalid endpoint, port or name")
    if root.exists():
        raise FileExistsError("Choose a new state directory")
    root.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(dir=root.parent))
    try:
        make_cert(tmp)
        write_private(tmp / "relay.sqlite3", b"")
        staff = {role: secrets.token_urlsafe(24) for role in ("admin", "observer")}
        with closing(sqlite3.connect(tmp / "relay.sqlite3")) as db, db:
            db.executescript(SCHEMA)
            for role, password in staff.items():
                salt = secrets.token_bytes(16)
                db.execute(
                    "INSERT INTO staff VALUES(?,?,?)", (role, salt, verifier(password, salt))
                )
            db.executemany(
                "INSERT INTO settings VALUES(?,?)",
                [
                    (k, json.dumps(v))
                    for k, v in {"endpoint": endpoint, "port": port, "name": name}.items()
                ],
            )
            audit(db, "operator", "server.register", name)
        tmp.rename(root)
        return staff
    finally:
        if tmp.exists():
            shutil.rmtree(tmp)
