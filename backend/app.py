import os
import time
from functools import wraps

import psycopg
from dotenv import load_dotenv
from flask import Flask, g, request
from flask_cors import CORS
from psycopg import errors as pg_errors

import auth_store
import db


load_dotenv()

# Browser origins allowed to call the API. Comma-separated in the env so
# deployed frontends can be added without a code change; the defaults cover
# the Vite dev server.
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app = Flask(__name__)
CORS(app, origins=allowed_origins)


# --- Session lifecycle (GEN-007/GEN-008, DEC-004) ----------------------------
# The API is the source of truth for session state: every authenticated
# request resets the inactivity timer, and an idle session gets a 401 with a
# session-expired message on its next request.

# 5 minutes is the DEC-004 default; the env var exists so deployments can
# change it without a code change. The admin-facing settings control is
# REQ-010 (separate ticket).
SESSION_IDLE_TIMEOUT_SECONDS = int(os.getenv("SESSION_IDLE_TIMEOUT", "300"))

# In-memory idle timer, keyed per user. Single-process Flask only — under
# multiple workers this map would diverge (known dev-scale limitation).
# Missing entries are treated as active, so a backend restart never
# mass-logs-out users. Logout revocation itself is durable in the sessions
# table (auth_store); this set is a fast path that also keeps revoked tokens
# rejected immediately even if the session row disappears later.
last_activity: dict[str, float] = {}
revoked_tokens: set[str] = set()


def now() -> float:
    """Clock indirection so tests can control time."""
    return time.time()


def login_required(view):
    """Reject requests without a valid session token (GEN-004).

    Verifies the Bearer token against the local sessions table (expiry and
    revocation checked server-side), enforces the idle timeout (GEN-008) and
    the revoked-token set (GEN-007), and stores the authenticated user on
    flask.g for the wrapped view.
    """

    @wraps(view)
    def wrapped(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        scheme, _, token = auth_header.partition(" ")
        token = token.strip()
        if scheme.lower() != "bearer" or not token:
            return {"error": "Authentication required"}, 401

        if token in revoked_tokens:
            return {"error": "Session expired"}, 401

        try:
            session = auth_store.resolve_token(token)
        except psycopg.OperationalError:
            return {"error": "Database is unavailable"}, 503

        if session is None or session["revoked"]:
            return {"error": "Invalid or expired token"}, 401

        user_id = session["user_id"]
        last_seen = last_activity.get(user_id)
        if (
            last_seen is not None
            and now() - last_seen > SESSION_IDLE_TIMEOUT_SECONDS
        ):
            return {"error": "Session expired due to inactivity"}, 401

        # Any authenticated request resets the idle timer (DEC-004).
        last_activity[user_id] = now()

        g.user = {"id": user_id, "email": session["email"]}
        return view(*args, **kwargs)

    return wrapped


@app.get("/api/health")
def health():
    return {"status": "ok"}, 200


@app.post("/api/login")
def login():
    request_data = request.get_json(silent=True) or {}
    if not isinstance(request_data, dict):
        return {"error": "Email and password are required"}, 400

    email = (request_data.get("email") or "").strip()
    password = request_data.get("password") or ""

    if not email or not password:
        return {"error": "Email and password are required"}, 400

    try:
        rows = db.query(
            "select id, email, password_hash from users where lower(email) = lower(%s)",
            (email,),
        )

        if not rows or not auth_store.verify_password(
            password, rows[0]["password_hash"]
        ):
            return {"error": "Invalid email or password"}, 401

        user = rows[0]
        session = auth_store.create_session(str(user["id"]))

        # A fresh login always starts with a full idle window (DEC-004).
        last_activity[str(user["id"])] = now()

        return {
            "message": "Login successful",
            "user": {
                "id": str(user["id"]),
                "email": user["email"],
            },
            "session": session,
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to complete login")
        return {"error": "Unable to process authentication"}, 502


@app.post("/api/signup")
def signup():
    request_data = request.get_json(silent=True) or {}
    if not isinstance(request_data, dict):
        return {"error": "Full name, email and password are required"}, 400

    full_name = (request_data.get("full_name") or "").strip()
    email = (request_data.get("email") or "").strip()
    password = request_data.get("password") or ""

    if not full_name:
        return {"error": "Full name is required"}, 400
    if not email:
        return {"error": "Email and password are required"}, 400
    if len(password) < 8:
        return {"error": "Password must be at least 8 characters"}, 400

    try:
        password_hash = auth_store.hash_password(password)

        # User and profile are created in one transaction — there is no
        # trigger anymore, so a missing profile row cannot happen.
        with db.transaction() as cur:
            cur.execute(
                """
                insert into users (email, password_hash)
                values (%s, %s)
                returning id, email
                """,
                (email, password_hash),
            )
            user = cur.fetchone()
            cur.execute(
                "insert into profiles (id, full_name) values (%s, %s)",
                (user["id"], full_name),
            )

        session = auth_store.create_session(str(user["id"]))
        last_activity[str(user["id"])] = now()

        # Open signup for now; DEC-003 (invitation flow replaces open
        # signup) retires this endpoint in a later ticket.
        return {
            "message": "Account created",
            "user": {
                "id": str(user["id"]),
                "email": user["email"],
            },
            "session": session,
        }, 201

    except pg_errors.UniqueViolation:
        return {"error": "An account with that email already exists"}, 409
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to complete signup")
        return {"error": "Account creation is unavailable"}, 502


@app.post("/api/logout")
def logout():
    """Revoke the caller's session server-side (GEN-007).

    The sessions row is marked revoked (durable — survives backend restarts)
    and the token is added to the in-memory set so it is rejected immediately
    even before any DB round-trip. Logout is idempotent from the client's
    perspective: any error is logged and still answered with 204.
    """
    auth_header = request.headers.get("Authorization", "")
    scheme, _, token = auth_header.partition(" ")
    token = token.strip()
    if scheme.lower() != "bearer" or not token:
        return {"error": "Authentication required"}, 401

    revoked_tokens.add(token)
    user_id = None
    try:
        session = auth_store.resolve_token(token)
        if session is not None:
            user_id = session["user_id"]
        auth_store.revoke_token(token)
    except Exception:
        app.logger.exception("Logout: unable to revoke session")

    if user_id is not None:
        last_activity.pop(user_id, None)

    return "", 204


@app.get("/api/inventory")
@login_required
def get_inventory():
    try:
        # unit_price is cast to float8 so psycopg returns a float rather than
        # a Decimal, which Flask's JSON encoder cannot serialize.
        rows = db.query(
            """
            select id, sku, name, description, category, quantity_on_hand,
                   reorder_level, unit_price::float8 as unit_price, is_active,
                   created_at, updated_at
            from inventory_items
            order by sku
            """
        )
        return {"data": rows}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to retrieve inventory")
        return {"error": "Unable to retrieve inventory"}, 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
