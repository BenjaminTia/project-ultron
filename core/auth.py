from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from core.config import settings
import secrets
import hashlib
import json
from pathlib import Path

AUTH_FILE = Path("data/auth.json")


def _load_auth():
    if AUTH_FILE.exists():
        return json.loads(AUTH_FILE.read_text())
    return {}


def _save_auth(data):
    AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
    AUTH_FILE.write_text(json.dumps(data, indent=2))


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


class AuthMiddleware:
    def __init__(self):
        self._setup_admin()

    def _setup_admin(self):
        auth = _load_auth()
        user = settings.ultron_admin_user or "benjamin"
        if user not in auth and settings.ultron_admin_password:
            auth[user] = {
                "password": _hash_password(settings.ultron_admin_password),
                "created": True
            }
            _save_auth(auth)

    def verify(self, username: str, password: str) -> bool:
        auth = _load_auth()
        entry = auth.get(username)
        if not entry:
            return False
        return entry["password"] == _hash_password(password)

    def create_user(self, username: str, password: str):
        auth = _load_auth()
        auth[username] = {"password": _hash_password(password), "created": True}
        _save_auth(auth)

    async def __call__(self, request: Request, call_next):
        if not settings.auth_enabled:
            return await call_next(request)

        public_paths = {"/login", "/api/login", "/static", "/"}
        if any(request.url.path.startswith(p) for p in public_paths):
            return await call_next(request)

        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if not token or token not in _load_auth().get("_tokens", {}):
            return JSONResponse(status_code=401, content={"detail": "Unauthorized"})

        return await call_next(request)


auth = AuthMiddleware()
