"""Password hashing (stdlib scrypt) and JWT helpers. No secrets are hardcoded."""
import base64
import hashlib
import hmac
import os
import secrets
import time

import jwt

_N, _R, _P = 2 ** 14, 8, 1


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return "scrypt$%d$%s$%s" % (_N, base64.b64encode(salt).decode(), base64.b64encode(h).decode())


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, n, salt, h = stored.split("$")
        if scheme != "scrypt":
            return False
        calc = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=int(n), r=_R, p=_P, dklen=32)
        return hmac.compare_digest(calc, base64.b64decode(h))
    except Exception:
        return False


def validate_password_strength(pw: str) -> list:
    errs = []
    if len(pw) < 10: errs.append("at least 10 characters")
    if pw.lower() == pw or pw.upper() == pw: errs.append("mixed upper and lower case")
    if not any(c.isdigit() for c in pw): errs.append("at least one digit")
    return errs


def create_token(subject: str, secret: str, minutes: int = 60, extra: dict = None) -> str:
    if not secret or len(secret) < 32:
        raise ValueError("JWT secret must be set and at least 32 characters")
    now = int(time.time())
    payload = {"sub": subject, "iat": now, "exp": now + minutes * 60, "jti": secrets.token_hex(8), **(extra or {})}
    return jwt.encode(payload, secret, algorithm="HS256")


def decode_token(token: str, secret: str) -> dict:
    """Raises jwt.PyJWTError on any invalid/expired token. Algorithm is pinned."""
    return jwt.decode(token, secret, algorithms=["HS256"])
