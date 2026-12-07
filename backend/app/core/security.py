"""Super Admin credentials and signed session tokens.

Tokens are stateless (HMAC-SHA256 over a small JSON payload), so they work across
serverless instances without a session store: "<base64url payload>.<base64url signature>".
"""

import base64
import hashlib
import hmac
import json
import time

from app.core.config import Settings

SUPER_ADMIN_ROLE = "Super Admin"


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def super_admin_enabled(settings: Settings) -> bool:
    return bool(settings.super_admin_password)


def _signing_key(settings: Settings) -> bytes:
    if settings.auth_secret:
        return settings.auth_secret.encode("utf-8")
    # Derived from the password: stable across instances, and rotating the password revokes sessions.
    return hashlib.sha256(b"palawi-session:" + (settings.super_admin_password or "").encode("utf-8")).digest()


def check_super_admin_credentials(settings: Settings, email: str, password: str) -> bool:
    if not super_admin_enabled(settings):
        return False
    email_ok = hmac.compare_digest(email.strip().lower().encode(), settings.super_admin_email.strip().lower().encode())
    password_ok = hmac.compare_digest(password.encode("utf-8"), (settings.super_admin_password or "").encode("utf-8"))
    return email_ok and password_ok


def create_token(settings: Settings, email: str, role: str = SUPER_ADMIN_ROLE) -> tuple[str, int]:
    """Returns (token, expiry as a Unix timestamp)."""
    expires = int(time.time()) + settings.session_hours * 3600
    payload = _b64encode(json.dumps({"sub": email, "role": role, "exp": expires}, separators=(",", ":")).encode())
    signature = _b64encode(hmac.new(_signing_key(settings), payload.encode("ascii"), hashlib.sha256).digest())
    return f"{payload}.{signature}", expires


def verify_token(settings: Settings, token: str) -> dict | None:
    """The token's payload if it is genuine and unexpired, otherwise None."""
    if not super_admin_enabled(settings) or token.count(".") != 1:
        return None
    payload, signature = token.split(".")
    expected = _b64encode(hmac.new(_signing_key(settings), payload.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(signature, expected):
        return None
    try:
        data = json.loads(_b64decode(payload))
    except ValueError:
        return None
    if not isinstance(data, dict) or data.get("exp", 0) < time.time():
        return None
    return data
