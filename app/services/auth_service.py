from datetime import datetime, timedelta, timezone
from sqlalchemy.exc import IntegrityError
from app.core.config import settings
from app.core.security import passwords, new_token, token_hash
from app.core.exceptions import fail
from app.models import User, AuthSession
from app.repositories.queries import one, rows


def profile(user):
    return {"id": user.id, "username": user.username, "role": user.role, "is_active": user.is_active}


def register(db, data):
    if len(data.password) < 8:
        fail("VALIDATION_ERROR", "Password must contain at least 8 characters", 422)
    user = User(username=data.username.lower(), password_hash=passwords.hash(data.password), role="CUSTOMER")
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        fail("USERNAME_EXISTS", "Username already exists")
    return profile(user)


def login(db, data):
    user = one(db, User, True, username=data.username.lower())
    if not user or not user.is_active or not passwords.verify(data.password, user.password_hash):
        fail("INVALID_CREDENTIALS", "Invalid credentials", 401)
    now = datetime.now(timezone.utc)
    for session in rows(db, AuthSession, True, user_id=user.id, revoked_at=None):
        session.revoked_at = now
    token = new_token(user.id)
    seconds = settings.session_expiry_minutes * 60
    db.add(AuthSession(user_id=user.id, token_hash=token_hash(token), created_at=now,
                       expires_at=now + timedelta(seconds=seconds)))
    return {"access_token": token, "token_type": "bearer", "expires_in": seconds}


def authenticate(db, token, role=None):
    if not token:
        fail("AUTHENTICATION_REQUIRED", "Bearer token required", 401)
    session = one(db, AuthSession, token_hash=token_hash(token))
    if not session:
        fail("INVALID_SESSION", "Invalid session", 401)
    user = one(db, User, True, id=session.user_id)
    session = one(db, AuthSession, True, id=session.id)
    if not user or not user.is_active or not session or session.revoked_at is not None or session.expires_at <= datetime.now(timezone.utc):
        fail("INVALID_SESSION", "Invalid or expired session", 401)
    if role and user.role != role:
        fail("FORBIDDEN", "Permission denied", 403)
    return user, session
