from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db
from .models import AdminUser

SESSION_COOKIE_NAME = "campusway_admin_session"


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    iterations = 210_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations)
    return f"pbkdf2_sha256${iterations}${salt}${base64.b64encode(digest).decode('ascii')}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iter_str, salt, expected_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        iterations = int(iter_str)
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
        )
        computed_b64 = base64.b64encode(digest).decode("ascii")
        return hmac.compare_digest(computed_b64, expected_b64)
    except Exception:
        return False


def _sign_payload(payload_b64: str, secret_key: str) -> str:
    sig = hmac.new(
        secret_key.encode("utf-8"), payload_b64.encode("utf-8"), hashlib.sha256
    ).digest()
    return base64.urlsafe_b64encode(sig).decode("ascii").rstrip("=")


def create_session_token(username: str, role: str) -> str:
    settings = get_settings()
    now = int(time.time())
    payload = {
        "sub": username,
        "role": role,
        "iat": now,
        "exp": now + settings.session_ttl_minutes * 60,
        "jti": secrets.token_hex(8),
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    signature = _sign_payload(payload_b64, settings.secret_key)
    return f"{payload_b64}.{signature}"


def decode_session_token(token: str) -> Optional[dict]:
    settings = get_settings()
    try:
        parts = token.split(".")
        if len(parts) != 2:
            return None
        payload_b64, sig = parts
        expected_sig = _sign_payload(payload_b64, settings.secret_key)
        if not hmac.compare_digest(sig, expected_sig):
            return None
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def ensure_bootstrap_admin(db: Session) -> None:
    settings = get_settings()
    existing = db.scalar(
        select(AdminUser).where(AdminUser.username == settings.admin_bootstrap_username)
    )
    if existing is None:
        user = AdminUser(
            username=settings.admin_bootstrap_username,
            password_hash=hash_password(settings.admin_bootstrap_password),
            role="admin",
            is_active=True,
        )
        db.add(user)
        db.commit()


def get_current_admin(
    authorization: Optional[str] = Header(default=None),
    session_cookie: Optional[str] = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    db: Session = Depends(get_db),
) -> AdminUser:
    token: Optional[str] = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif session_cookie:
        token = session_cookie.strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin authentication required.",
        )

    payload = decode_session_token(token)
    if not payload or not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired admin session.",
        )

    user = db.scalar(
        select(AdminUser).where(
            AdminUser.username == payload["sub"],
            AdminUser.is_active.is_(True),
        )
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin account not found or inactive.",
        )
    return user
