import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.core.database import connection

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"


def secret_key() -> str:
    value = os.getenv("JWT_SECRET_KEY")
    if not value:
        raise RuntimeError("JWT_SECRET_KEY must be configured")
    return value


def hash_password(value: str) -> str:
    return password_hash.hash(value)


def verify_password(value: str, hashed: str) -> bool:
    return password_hash.verify(value, hashed)


def access_token(user_id: str, roles: list[str]) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "roles": roles, "type": "access", "iat": now, "exp": now + timedelta(minutes=15)}, secret_key(), algorithm=ALGORITHM)


def create_refresh_token(user_id: str) -> str:
    raw = secrets.token_urlsafe(48)
    digest = hashlib.sha256(raw.encode()).hexdigest()
    with connection() as conn:
        conn.execute("INSERT INTO identity.refresh_sessions (user_id, token_hash, expires_at) VALUES (%s, %s, %s)", (user_id, digest, datetime.now(timezone.utc) + timedelta(days=30)))
    return raw


def refresh_user(raw_token: str) -> tuple[str, list[str]] | None:
    digest = hashlib.sha256(raw_token.encode()).hexdigest()
    with connection() as conn:
        row = conn.execute("SELECT s.user_id FROM identity.refresh_sessions s WHERE s.token_hash = %s AND s.revoked_at IS NULL AND s.expires_at > now()", (digest,)).fetchone()
        if not row:
            return None
        conn.execute("UPDATE identity.refresh_sessions SET revoked_at = now() WHERE token_hash = %s", (digest,))
        roles = [role[0] for role in conn.execute("SELECT r.name FROM identity.roles r JOIN identity.user_roles ur ON ur.role_id = r.role_id WHERE ur.user_id = %s", (row[0],)).fetchall()]
    return str(row[0]), roles
