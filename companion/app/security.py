"""Authentication and browser-request checks for the loopback API.

Run `python -m app.security rotate` to replace the token (restart the Companion afterwards).
"""

from __future__ import annotations

import secrets
import sys
from pathlib import Path

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

TOKEN_FILE = "auth_token"
_bearer = HTTPBearer(auto_error=False)


def write_new_token(data_dir: Path) -> str:
    data_dir.mkdir(parents=True, exist_ok=True)
    token = secrets.token_urlsafe(32)
    path = data_dir / TOKEN_FILE
    path.write_text(token, encoding="ascii")
    path.chmod(0o600)  # advisory on Windows; %LOCALAPPDATA% is already per-user
    return token


def load_or_create_token(data_dir: Path) -> str:
    path = data_dir / TOKEN_FILE
    if path.is_file():
        token = path.read_text(encoding="ascii").strip()
        if len(token) >= 32:
            return token
    return write_new_token(data_dir)


async def require_token(request: Request) -> None:
    """Dependency for every endpoint except health."""
    credentials: HTTPAuthorizationCredentials | None = await _bearer(request)
    expected: str = request.app.state.auth_token
    if credentials is None or not secrets.compare_digest(credentials.credentials.encode(), expected.encode()):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, "Missing or invalid token", headers={"WWW-Authenticate": "Bearer"}
        )


class OriginGuard:
    """Reject HTTP and WebSocket requests carrying an Origin that is not allowed.

    CORS only stops a page from reading a response; this stops the request from running.
    Requests without an Origin header (scripts, curl) are left to token authentication.
    """

    def __init__(self, app: ASGIApp, allowed_origins: list[str]) -> None:
        self.app = app
        self.allowed = frozenset(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] in ("http", "websocket"):
            origin = dict(scope["headers"]).get(b"origin")
            if origin is not None and origin.decode("latin-1") not in self.allowed:
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                    return
                await JSONResponse({"detail": "Origin not allowed"}, status_code=403)(scope, receive, send)
                return
        await self.app(scope, receive, send)


class BodyLimit:
    """Refuse large request bodies before they are read into memory."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] in ("POST", "PATCH", "PUT"):
            length = dict(scope["headers"]).get(b"content-length")
            # Without a declared length the size cannot be checked up front.
            if length is None or not length.isdigit():
                await JSONResponse({"detail": "Content-Length required"}, status_code=411)(scope, receive, send)
                return
            if int(length) > self.max_bytes:
                await JSONResponse({"detail": "Request too large"}, status_code=413)(scope, receive, send)
                return
        await self.app(scope, receive, send)


if __name__ == "__main__":
    from .config import get_settings

    if sys.argv[1:] != ["rotate"]:
        sys.exit("usage: python -m app.security rotate")
    write_new_token(get_settings().data_dir)
    print(f"New token written to {get_settings().data_dir / TOKEN_FILE}. Restart the Companion.")
