
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt

from jose import JWTError, jwt

from config import settings


def _password_bytes(password: str) -> bytes:
    password_bytes = password.encode("utf-8")

    if len(password_bytes) > 72:
        raise ValueError("La contraseña no puede superar los 72 bytes")

    return password_bytes


def hash_password(password: str) -> str:
    password_bytes = _password_bytes(password)

    return bcrypt.hashpw(
        password_bytes,
        bcrypt.gensalt()
    ).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        password_bytes = _password_bytes(password)

        return bcrypt.checkpw(
            password_bytes,
            password_hash.encode("utf-8")
        )

    except (TypeError, ValueError, UnicodeError):
        return False


def password_token_version(password_hash: str) -> str:
    secret_key = settings.SECRET_KEY.get_secret_value().encode("utf-8")
    return hmac.new(
        secret_key,
        b"password-token-version:" + password_hash.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def create_access_token(subject: str, password_hash: str) -> str:
    now = datetime.now(timezone.utc)
    expire = now + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "pwdv": password_token_version(password_hash),
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.ALGORITHM,
    )


def decode_access_token(token: str) -> dict[str, Any] | None:
    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY.get_secret_value(),
            algorithms=[settings.ALGORITHM],
        )

    except JWTError:
        return None

