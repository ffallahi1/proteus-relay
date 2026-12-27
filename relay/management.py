import base64
import binascii
import ipaddress
import json
import sqlite3
import time
from collections import deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from . import VERSION, WIRE
from .profile import provision
from .store import audit


class NewUser(BaseModel):
    name: str = Field(min_length=1, max_length=80, pattern=r"^[\w .@-]+$")


class NewDevice(BaseModel):
    user_id: int = Field(gt=0)
    label: str = Field(min_length=1, max_length=80, pattern=r"^[\w .@-]+$")
    days: int = Field(ge=1, le=90, default=30)


class Node(NewUser):
    endpoint: str = Field(max_length=45)
    port: int = Field(ge=1, le=65535)


def app_for(store, gateway):
    app = FastAPI(title="Proteus Relay management", version=VERSION, docs_url=None, redoc_url=None)
    attempts = deque()
    # One operator console per node. Only password verifiers are retained persistently.
    import asyncio
    import hashlib
    import hmac
    import secrets

    cache = {}
    cache_key = secrets.token_bytes(32)
    verify_slot = asyncio.Semaphore(1)

    @app.middleware("http")
    async def auth(req: Request, call_next):
        value = req.headers.get("authorization", "")
        role = None
        if value.startswith("Basic ") and len(value) < 1024:
            cache_id = hmac.new(cache_key, value.encode(), hashlib.sha256).digest()
            t = time.monotonic()
            if cache_id in cache and cache[cache_id][1] > t:
                role = cache[cache_id][0]
            else:
                while attempts and t - attempts[0] > 60:
                    attempts.popleft()
                if len(attempts) >= 20:
                    return JSONResponse({"detail": "Try again in one minute"}, 429)
                attempts.append(t)
                try:
                    user, pw = base64.b64decode(value[6:], validate=True).decode().split(":", 1)
                    async with verify_slot:
                        verified = await asyncio.to_thread(store.valid_staff, user, pw)
                    if verified:
                        role = user
                        cache[cache_id] = (role, t + 30)
                except (ValueError, binascii.Error):
                    pass
        if not role:
            return JSONResponse(
                {"detail": "Sign in"}, 401, headers={"WWW-Authenticate": 'Basic realm="Relay"'}
            )
        if req.method not in ("GET", "HEAD") and (
            role != "admin" or req.headers.get("x-relay-action") != "1"
        ):
            return JSONResponse({"detail": "Administrator action required"}, 403)
        result = await call_next(req)
        result.headers.update(
            {
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
            }
        )
        return result

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index():
        return Path(__file__).with_name("dashboard.html").read_text()

    @app.get("/dashboard.js", include_in_schema=False)
    def js():
        from fastapi.responses import Response

        return Response(
            Path(__file__).with_name("dashboard.js").read_text(), media_type="text/javascript"
        )

    @app.get("/dashboard.css", include_in_schema=False)
    def css():
        from fastapi.responses import Response

        return Response(
            Path(__file__).with_name("dashboard.css").read_text(), media_type="text/css"
        )

    @app.get("/api/status")
    def status():
        cfg = store.settings()
        return {
            "name": cfg["name"],
            "version": VERSION,
            "wire": WIRE,
            "active": gateway.digest,
            "selected": cfg.get("active"),
            "sessions": len(gateway.sessions),
            "received": gateway.stats.received,
            "sent": gateway.stats.sent,
            "lab": bool(gateway.policy.lab_ports),
            "transport": "Proteus 0.3.0 + fixed-peer adapter",
        }

    @app.get("/api/inventory")
    def inventory():
        with store.db() as db:

            def rows(query):
                return [dict(r) for r in db.execute(query)]

            return {
                "users": rows("SELECT id,name FROM users ORDER BY id"),
                "devices": rows("SELECT id,user_id,label,expires,revoked FROM devices ORDER BY id"),
                "specs": rows("SELECT digest,added FROM specs ORDER BY added"),
                "audit": rows("SELECT * FROM audit ORDER BY id DESC LIMIT 100"),
            }

    @app.post("/api/users", status_code=201)
    def add_user(data: NewUser):
        try:
            return {"id": store.add_user(data.name)}
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Name already exists") from None

    @app.post("/api/devices", status_code=201)
    def issue(data: NewDevice):
        try:
            did, file, code = provision(store, gateway.digest, data.user_id, data.label, data.days)
        except (sqlite3.IntegrityError, OverflowError):
            # OverflowError: a user_id past 64 bits, which no user can have (baseline F-14).
            raise HTTPException(404, "Unknown user") from None
        return {"id": did, "profile": base64.b64encode(file).decode(), "unlock_code": code}

    @app.delete("/api/devices/{device_id}")
    def revoke(device_id: int):
        try:
            revoked = store.revoke(device_id)
        except OverflowError:
            # A device_id past 64 bits, which no device can have (baseline F-14).
            revoked = False
        if not revoked:
            raise HTTPException(404, "Unknown device")
        return {"revoked": True}

    @app.get("/api/servers")
    def servers():
        cfg = store.settings()
        with store.db() as db:
            return {
                "local": {key: cfg[key] for key in ("name", "endpoint", "port")},
                "registered": [dict(row) for row in db.execute("SELECT * FROM nodes ORDER BY id")],
            }

    @app.post("/api/servers", status_code=201)
    def register(data: Node):
        try:
            ip = str(ipaddress.ip_address(data.endpoint))
        except ValueError:
            raise HTTPException(422, "Invalid IP address") from None
        try:
            with store.db() as db:
                node = db.execute(
                    "INSERT INTO nodes(name,endpoint,port) VALUES(?,?,?)",
                    (data.name, ip, data.port),
                ).lastrowid
                audit(db, "admin", "server.register", node)
                return {"id": node}
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Name already exists") from None

    @app.put("/api/settings")
    def settings(data: NewUser):
        with store.db() as db:
            db.execute("UPDATE settings SET value=? WHERE key='name'", (json.dumps(data.name),))
            audit(db, "admin", "server.rename", "local")
        return {"name": data.name}

    schema = app.openapi()
    schema["components"].setdefault("securitySchemes", {})["staff"] = {
        "type": "http",
        "scheme": "basic",
    }
    schema["security"] = [{"staff": []}]
    for path in schema["paths"].values():
        for method, operation in path.items():
            if method in {"post", "delete", "put"}:
                operation.setdefault("parameters", []).append(
                    {
                        "name": "X-Relay-Action",
                        "in": "header",
                        "required": True,
                        "description": "Administrator intent header",
                        "schema": {"type": "string", "enum": ["1"]},
                    }
                )
    return app
