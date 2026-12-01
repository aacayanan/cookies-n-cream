"""Password hashing and opaque session tokens (self-managed auth).

Sessions live in the local `sessions` table, so logout revocation survives
backend restarts and login_required verifies with one local DB lookup —
no external auth service.
"""

import secrets
import time

import bcrypt

import db

# 1 hour, matching the previous Supabase default access-token lifetime.
SESSION_TTL_SECONDS = 3600


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), password_hash.encode())
    except ValueError:
        # Malformed hash in storage — treat as a failed login, not a crash.
        return False


def create_session(user_id: str) -> dict:
    """Insert a session row and return the frontend session payload."""
    token = secrets.token_urlsafe(32)
    expires_at = int(time.time()) + SESSION_TTL_SECONDS
    db.query(
        """
        insert into sessions (token, user_id, expires_at)
        values (%s, %s, to_timestamp(%s))
        """,
        (token, user_id, expires_at),
    )
    return {
        "access_token": token,
        "expires_at": expires_at,
        "token_type": "bearer",
    }


def resolve_token(token: str) -> dict | None:
    """Return {user_id, email, revoked} for a live token, else None.

    Revoked rows are kept (audit trail) but never resolve as valid.
    """
    rows = db.query(
        """
        select s.user_id, u.email, s.revoked_at
        from sessions s
        join users u on u.id = s.user_id
        where s.token = %s
          and s.expires_at > to_timestamp(%s)
        """,
        (token, int(time.time())),
    )
    if not rows:
        return None
    row = rows[0]
    return {
        "user_id": str(row["user_id"]),
        "email": row["email"],
        "revoked": row["revoked_at"] is not None,
    }


def revoke_token(token: str) -> None:
    db.query(
        "update sessions set revoked_at = now() where token = %s and revoked_at is null",
        (token,),
    )
