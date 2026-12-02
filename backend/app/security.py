"""Password hashing and signed access tokens using only the standard library.

* Passwords: PBKDF2-HMAC-SHA256, 200 000 iterations, per-user random salt.
* Tokens: compact HMAC-SHA256 signed tokens (JWT-like, HS256) with expiry.
  The role is inside the signed payload, so it cannot be changed by the client.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time

SECRET_KEY = os.environ.get("GIGWORK_SECRET") or secrets.token_urlsafe(48)
TOKEN_TTL_SECONDS = 60 * 60 * 8
_ITER = 200_000


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Şifre en az 8 karakter olmalıdır")
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITER)
    return f"pbkdf2_sha256${_ITER}${salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt_hex, dk_hex = stored.split("$")
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
    return hmac.compare_digest(dk.hex(), dk_hex)


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _unb64(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def create_token(user_id: str, role: str, business_id: str | None = None,
                 ttl: int = TOKEN_TTL_SECONDS, now: float | None = None) -> str:
    header = _b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    issued = int(now if now is not None else time.time())
    payload = _b64(json.dumps({"sub": user_id, "role": role, "bid": business_id,
                               "iat": issued, "exp": issued + ttl}).encode())
    sig = hmac.new(SECRET_KEY.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64(sig)}"


class InvalidToken(Exception):
    pass


def decode_token(token: str, now: float | None = None) -> dict:
    try:
        header, payload, sig = token.split(".")
    except ValueError:
        raise InvalidToken("Biçim hatalı") from None
    expected = hmac.new(SECRET_KEY.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(_b64(expected), sig):
        raise InvalidToken("İmza geçersiz")
    data = json.loads(_unb64(payload))
    if data["exp"] <= (now if now is not None else time.time()):
        raise InvalidToken("Oturum süresi doldu")
    return data
