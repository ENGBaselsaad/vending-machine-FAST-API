
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.config import settings


passwords = PasswordHash.recommended()


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def new_token(user_id):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(
            minutes=settings.session_expiry_minutes
        ),
        "jti": secrets.token_urlsafe(16)
    }

    return jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm="HS256"
    )


def decode_token(token):
    return jwt.decode(
        token,
        settings.jwt_secret.get_secret_value(),
        algorithms=["HS256"],
        options={
            "require": ["sub", "iat", "exp", "jti"]
        }
    )
