"""Optional single-operator lock for the local Studio server."""

import os
import secrets
import time
from threading import Lock

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, SecretStr

router = APIRouter(prefix="/api/session")
COOKIE = "lensborne_session"
TTL = 12 * 3600
_sessions: dict[str, float] = {}
_lock = Lock()


def authorized(request: Request):
    if not os.getenv("LENSBORNE_PASSWORD"):
        return True
    with _lock:
        return _sessions.get(request.cookies.get(COOKIE, ""), 0) > time.monotonic()


async def protect(request: Request, call_next):
    if (
        request.url.path.startswith("/api/")
        and request.url.path != "/api/session"
        and not authorized(request)
    ):
        return JSONResponse({"detail": "Sign in to Studio."}, status_code=401)
    return await call_next(request)


@router.get("")
def status(request: Request):
    return {
        "enabled": bool(os.getenv("LENSBORNE_PASSWORD")),
        "authenticated": authorized(request),
    }


class Login(BaseModel):
    password: SecretStr = Field(min_length=1, max_length=1024)


@router.post("")
def login(data: Login, request: Request, response: Response):
    password = os.getenv("LENSBORNE_PASSWORD")
    if not password or not secrets.compare_digest(
        password.encode(), data.password.get_secret_value().encode()
    ):
        raise HTTPException(401, "Invalid Studio password.")
    key = secrets.token_urlsafe(32)
    now = time.monotonic()
    with _lock:
        for old in list(_sessions):
            if _sessions[old] <= now:
                _sessions.pop(old)
        _sessions.pop(request.cookies.get(COOKIE, ""), None)
        _sessions[key] = now + TTL
    response.set_cookie(
        COOKIE,
        key,
        max_age=TTL,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
    )
    return status(request) | {"authenticated": True}


@router.delete("")
def logout(request: Request, response: Response):
    with _lock:
        _sessions.pop(request.cookies.get(COOKIE, ""), None)
    response.delete_cookie(COOKIE)
    return {"authenticated": False}
