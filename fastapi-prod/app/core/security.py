import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta

import hashlib
import hmac
import os
import jwt

from app.core.config import get_settings

settings = get_settings()
ALGORITHM = "HS256"
_PBKDF2_ITERATIONS = 100_000


def hash_password(password: str) -> str:
    """Hash a plain-text password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = os.urandom(16).hex()
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return f"{salt}${digest}"


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plain-text password against a stored PBKDF2 salt$digest hash."""
    if "$" not in stored_hash:
        return False
    salt, expected_digest = stored_hash.split("$", 1)
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        _PBKDF2_ITERATIONS,
    ).hex()
    return hmac.compare_digest(actual_digest, expected_digest)


def create_access_token(subject: str, role: str = "user") -> str:
    """Create a signed JWT access token."""
    """Create a signed JWT access token."""
    expire = datetime.now(UTC) + timedelta(minutes=60)
    payload = {"sub": subject, "role": role, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a signed JWT access token."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
