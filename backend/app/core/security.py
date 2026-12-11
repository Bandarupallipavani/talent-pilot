"""Password hashing, JWTs, and symmetric encryption for secrets at rest."""
import base64
import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings

_ph = PasswordHasher()


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    try:
        return _ph.verify(hashed, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def _token(sub: str, kind: str, ttl: timedelta, extra: dict | None = None) -> str:
    now = datetime.now(UTC)
    payload = {"sub": sub, "type": kind, "iat": now, "exp": now + ttl, "jti": uuid.uuid4().hex}
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: str, role: str, org_id: str | None) -> str:
    return _token(user_id, "access", timedelta(minutes=settings.access_token_minutes), {"role": role, "org": org_id})


def create_refresh_token(user_id: str, token_version: int) -> str:
    return _token(user_id, "refresh", timedelta(days=settings.refresh_token_days), {"ver": token_version})


def decode_token(token: str, expected_type: str) -> dict:
    payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    if payload.get("type") != expected_type:
        raise jwt.InvalidTokenError("wrong token type")
    return payload


def _fernet() -> Fernet:
    key = settings.encryption_key
    if not key:
        # Derive a stable key from the JWT secret for development. Production must set ENCRYPTION_KEY.
        if settings.is_production:
            raise RuntimeError("ENCRYPTION_KEY must be set in production")
        key = base64.urlsafe_b64encode(hashlib.sha256(settings.jwt_secret.encode()).digest()).decode()
    return Fernet(key)


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except InvalidToken as e:
        raise ValueError("cannot decrypt secret (wrong ENCRYPTION_KEY?)") from e


def random_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)
