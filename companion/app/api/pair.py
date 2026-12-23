"""One-click pairing: the Chrome extension receives the token after the user clicks Allow.

The question is a Windows dialog, not a web page. A web page, or another account on this PC, can send
requests to the loopback port, but only the person at this desktop can click the dialog.
"""

from __future__ import annotations

import asyncio
import ctypes
import logging
import secrets
import sys
import time
from dataclasses import dataclass

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from ..config import EXTENSION_ORIGIN

log = logging.getLogger(__name__)
router = APIRouter(prefix="/pair", tags=["pair"])

TTL_SECONDS = 120
DENY_COOLDOWN_SECONDS = 30


def ask_user(code: str) -> bool:
    """Show the Allow question on this user's desktop. Anything but an explicit Yes is a No."""
    if sys.platform != "win32":
        return False
    text = (f"Allow the GolpoVerse Chrome extension to use GolpoVerse on this computer?\n\n"
            f"Code: {code}\n\n"
            "Choose Yes only if you just clicked Connect and the extension shows the same code.")
    # Yes/No, question icon, No as the default, system modal, brought to the front.
    flags = 0x4 | 0x20 | 0x100 | 0x1000 | 0x10000 | 0x40000
    return ctypes.windll.user32.MessageBoxW(None, text, "GolpoVerse", flags) == 6


@dataclass
class Pairing:
    id: str
    secret: str
    created: float
    state: str = "waiting"  # waiting, allowed, denied


class PairingDesk:
    """At most one question at a time."""

    def __init__(self, confirm=ask_user, clock=time.monotonic) -> None:
        self.confirm = confirm
        self.clock = clock
        self.pairing: Pairing | None = None
        self.asking: asyncio.Task | None = None
        self.quiet_until = 0.0

    def start(self) -> tuple[Pairing, str]:
        if self.asking and not self.asking.done():
            raise HTTPException(409, "A question is already open on this computer. Answer it first.")
        if self.clock() < self.quiet_until:
            raise HTTPException(429, "Connecting was just refused. Wait half a minute and try again.")
        pairing = Pairing(secrets.token_urlsafe(16), secrets.token_urlsafe(32), self.clock())
        code = f"{secrets.randbelow(10_000):04d}"
        self.pairing = pairing
        self.asking = asyncio.create_task(self._ask(pairing, code))
        return pairing, code

    async def _ask(self, pairing: Pairing, code: str) -> None:
        allowed = await asyncio.to_thread(self.confirm, code)
        pairing.state = "allowed" if allowed else "denied"
        if not allowed:
            self.quiet_until = self.clock() + DENY_COOLDOWN_SECONDS
        log.info("Extension pairing %s", pairing.state)

    def claim(self, pairing_id: str, secret: str) -> str:
        """The state of a pairing. An allowed pairing is handed out once."""
        pairing = self.pairing
        if (pairing is None or pairing.id != pairing_id
                or not secrets.compare_digest(pairing.secret.encode(), secret.encode())):
            raise HTTPException(410, "This request is no longer valid. Click Connect again.")
        if self.clock() - pairing.created > TTL_SECONDS:
            self.pairing = None
            raise HTTPException(410, "This request expired. Click Connect again.")
        if pairing.state != "waiting":
            self.pairing = None
        return pairing.state


def _only_the_extension(request: Request) -> None:
    if request.headers.get("origin") != EXTENSION_ORIGIN:
        raise HTTPException(403, "Only the GolpoVerse extension can connect this way.")


class Claim(BaseModel):
    id: str = Field(max_length=100)
    secret: str = Field(max_length=100)


@router.post("/request")
async def request_pairing(request: Request) -> dict:
    _only_the_extension(request)
    pairing, code = request.app.state.pairing.start()
    return {"id": pairing.id, "secret": pairing.secret, "code": code, "expires_in": TTL_SECONDS}


@router.post("/claim")
async def claim_pairing(claim: Claim, request: Request, response: Response) -> dict:
    _only_the_extension(request)
    state = request.app.state.pairing.claim(claim.id, claim.secret)
    if state == "denied":
        raise HTTPException(403, "The request was refused on this computer.")
    if state == "waiting":
        response.status_code = 202
        return {"status": "waiting"}
    response.headers["Cache-Control"] = "no-store"
    return {"status": "allowed", "token": request.app.state.auth_token}
