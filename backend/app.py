import os
import re
import secrets
import time
from datetime import datetime, timedelta, timezone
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


def _load_profile(user_id):
    """Fetch the user's role, organization, and activation state (GEN-005).

    Read per protected request, never cached in the token, so role changes
    and deactivation take effect on the next request.
    """
    rows = db.query(
        """
        select p.role, p.org_id, p.is_active, o.name as org_name
        from profiles p
        join organizations o on o.id = p.org_id
        where p.id = %s
        """,
        (user_id,),
    )
    return rows[0] if rows else None


def login_required(view):
    """Reject requests without a valid session token (GEN-004).

    Verifies the Bearer token against the local sessions table (expiry and
    revocation checked server-side), enforces the idle timeout (GEN-008) and
    the revoked-token set (GEN-007), loads the caller's profile (role and
    organization, GEN-005 — deactivated accounts are barred), and stores the
    authenticated user on flask.g for the wrapped view.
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

        try:
            profile = _load_profile(user_id)
        except psycopg.OperationalError:
            return {"error": "Database is unavailable"}, 503

        # Deny by default: no profile row means the account is not usable.
        if profile is None:
            return {"error": "Account is not configured"}, 403
        if not profile["is_active"]:
            return {"error": "Account is deactivated"}, 403

        # Any authenticated request resets the idle timer (DEC-004) — only
        # once the request has passed the account checks above.
        last_activity[user_id] = now()

        g.user = {
            "id": user_id,
            "email": session["email"],
            "role": profile["role"],
            "org_id": str(profile["org_id"]),
            "org_name": profile["org_name"],
        }
        return view(*args, **kwargs)

    return wrapped


def require_role(*allowed_roles):
    """Restrict a view (already behind login_required) to given roles.

    Server-side enforcement of the DEC-002 permission matrix (GEN-005):
    unknown or missing roles are denied by default. Views stack this after
    @login_required, e.g. @login_required then @require_role("admin").
    """

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = getattr(g, "user", None)
            if user is None or user.get("role") not in allowed_roles:
                return {
                    "error": "You do not have permission to perform this action"
                }, 403
            return view(*args, **kwargs)

        return wrapped

    return decorator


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
            """
            select u.id, u.email, u.password_hash,
                   p.role, p.org_id, p.is_active, o.name as org_name
            from users u
            join profiles p on p.id = u.id
            join organizations o on o.id = p.org_id
            where lower(u.email) = lower(%s)
            """,
            (email,),
        )

        if not rows or not auth_store.verify_password(
            password, rows[0]["password_hash"]
        ):
            return {"error": "Invalid email or password"}, 401

        user = rows[0]
        if not user["is_active"]:
            return {"error": "Account is deactivated"}, 401

        session = auth_store.create_session(str(user["id"]))

        # A fresh login always starts with a full idle window (DEC-004).
        last_activity[str(user["id"])] = now()

        return {
            "message": "Login successful",
            "user": {
                "id": str(user["id"]),
                "email": user["email"],
                "role": user["role"],
                "org": {"id": str(user["org_id"]), "name": user["org_name"]},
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
    """Retired by the invitation flow (DEC-003): accounts are created via
    /api/invitations only. The route stays so stale clients get a clean 410
    rather than a 404."""
    return {
        "error": "Signup is by invitation only. Ask an administrator for an "
        "invitation link."
    }, 410


@app.post("/api/invitations")
@login_required
@require_role("admin")
def create_invitation():
    request_data = request.get_json(silent=True) or {}
    if not isinstance(request_data, dict):
        return {"error": "Email and role are required"}, 400

    email = (request_data.get("email") or "").strip()
    role = request_data.get("role") or "member"

    if not email:
        return {"error": "Email is required"}, 400
    if role not in ("member", "admin"):
        return {"error": "Role must be 'member' or 'admin'"}, 400

    # The invitation always targets the caller's own organization; a
    # client-supplied org is never trusted.
    org_id = g.user["org_id"]

    try:
        pending = db.query(
            """
            select id from invitations
            where lower(email) = lower(%s)
              and org_id = %s
              and accepted_at is null
              and expires_at > now()
            """,
            (email, org_id),
        )
        if pending:
            return {"error": "An invitation for that email is already pending"}, 409

        token = secrets.token_urlsafe(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=auth_store.INVITATION_TTL_SECONDS
        )
        with db.transaction() as cur:
            cur.execute(
                """
                insert into invitations (org_id, email, role, token_hash,
                                         expires_at, invited_by)
                values (%s, %s, %s, %s, %s, %s)
                returning id, email, role, expires_at
                """,
                (
                    org_id,
                    email,
                    role,
                    auth_store.hash_token(token),
                    expires_at,
                    g.user["id"],
                ),
            )
            invitation = cur.fetchone()

        # The raw token is returned exactly once — only its hash is stored.
        return {
            "message": "Invitation created",
            "invitation": {
                "id": str(invitation["id"]),
                "email": invitation["email"],
                "role": invitation["role"],
                "expires_at": invitation["expires_at"].isoformat(),
            },
            "invite_url": f"/accept-invite?token={token}",
        }, 201

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to create invitation")
        return {"error": "Unable to create invitation"}, 502


@app.get("/api/invitations")
@login_required
@require_role("admin")
def list_invitations():
    try:
        rows = db.query(
            """
            select id, email, role, expires_at, accepted_at, created_at
            from invitations
            where org_id = %s
            order by created_at desc
            """,
            (g.user["org_id"],),
        )
        return {
            "data": [
                {
                    "id": str(row["id"]),
                    "email": row["email"],
                    "role": row["role"],
                    "expires_at": row["expires_at"].isoformat(),
                    "accepted_at": (
                        row["accepted_at"].isoformat()
                        if row["accepted_at"] is not None
                        else None
                    ),
                    "created_at": row["created_at"].isoformat(),
                }
                for row in rows
            ]
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list invitations")
        return {"error": "Unable to list invitations"}, 500


@app.post("/api/invitations/<token>/accept")
def accept_invitation(token):
    request_data = request.get_json(silent=True) or {}
    if not isinstance(request_data, dict):
        return {"error": "Full name and password are required"}, 400

    full_name = (request_data.get("full_name") or "").strip()
    password = request_data.get("password") or ""

    if not full_name:
        return {"error": "Full name is required"}, 400
    if len(password) < 8:
        return {"error": "Password must be at least 8 characters"}, 400

    try:
        rows = db.query(
            """
            select i.id, i.org_id, i.email, i.role, i.expires_at, i.accepted_at,
                   o.name as org_name
            from invitations i
            join organizations o on o.id = i.org_id
            where i.token_hash = %s
            """,
            (auth_store.hash_token(token),),
        )
        if not rows:
            return {"error": "Invitation not found"}, 404
        invitation = rows[0]

        if invitation["accepted_at"] is not None:
            return {"error": "This invitation has already been used"}, 410
        if invitation["expires_at"] <= datetime.now(timezone.utc):
            return {"error": "This invitation has expired"}, 410

        password_hash = auth_store.hash_password(password)

        # Account + profile + single-use marking in one transaction; the
        # accepted_at guard makes a concurrent double-accept fail cleanly.
        with db.transaction() as cur:
            cur.execute(
                """
                insert into users (email, password_hash)
                values (%s, %s)
                returning id, email
                """,
                (invitation["email"], password_hash),
            )
            user = cur.fetchone()
            cur.execute(
                """
                insert into profiles (id, org_id, full_name, role)
                values (%s, %s, %s, %s)
                """,
                (user["id"], invitation["org_id"], full_name, invitation["role"]),
            )
            cur.execute(
                """
                update invitations set accepted_at = now()
                where id = %s and accepted_at is null
                """,
                (invitation["id"],),
            )

        session = auth_store.create_session(str(user["id"]))
        last_activity[str(user["id"])] = now()

        return {
            "message": "Account created",
            "user": {
                "id": str(user["id"]),
                "email": user["email"],
                "role": invitation["role"],
                "org": {
                    "id": str(invitation["org_id"]),
                    "name": invitation["org_name"],
                },
            },
            "session": session,
        }, 201

    except pg_errors.UniqueViolation:
        return {"error": "An account with that email already exists"}, 409
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to accept invitation")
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


# --- Customers (C2, REQ-005/UC-04, ORD-002, GEN-013/GEN-014) -----------------
# A customer is one `customers` row plus up to two `customer_addresses` child
# rows (kind: shipping/billing). Both roles read their own organization's
# customers; only admins create/update/delete (DEC-002). Names are free text,
# stored verbatim, so hyphenated components survive (GEN-013).

CUSTOMER_STATUSES = ("preferred", "ok", "shaky")
_ADDRESS_FIELDS = ("address_line_1", "address_line_2", "city", "state", "postal_code")
_EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def _text(value):
    """Trim a JSON string field, treating anything else as empty."""
    return value.strip() if isinstance(value, str) else ""


def _iso(value):
    """Serialize a timestamp for JSON; tests may seed plain strings."""
    return value.isoformat() if hasattr(value, "isoformat") else value


def _build_search_pattern(term):
    """Translate the user's glob search into a SQL ILIKE pattern (GEN-014).

    `*` matches any run of characters and `?` matches exactly one; literal
    `%`, `_` and `\\` typed by the user are escaped so they match verbatim.
    Matching is "contains": ILIKE matches the whole string, so the pattern is
    padded with `%` at each edge that does not already carry one. That makes
    `Sm*` and `O*-Bri` behave as users expect (`O*-Bri` finds
    "O'Neil-Brian"). Returns None for a blank term (no search filter).
    """
    term = (term or "").strip()
    if not term:
        return None

    escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = escaped.replace("*", "%").replace("?", "_")
    if not pattern.startswith("%"):
        pattern = f"%{pattern}"
    if not pattern.endswith("%"):
        pattern = f"{pattern}%"
    return pattern


def _clean_address(value):
    """Normalize an address object; blank fields become None."""
    if not isinstance(value, dict):
        return None
    cleaned = {}
    for field in _ADDRESS_FIELDS:
        text = _text(value.get(field))
        cleaned[field] = text or None
    return cleaned


def _validate_customer_payload(request_data):
    """Return (payload, None) or (None, error message).

    Name and a shipping address line 1 are the minimum (UT-025). Status must
    be one of the enum values (UT-027); email is optional but format-checked.
    Billing defaults to a copy of shipping ("same as shipping").
    """
    if not isinstance(request_data, dict):
        return None, "Name and shipping address are required"

    name = _text(request_data.get("name"))
    if not name:
        return None, "Name is required"

    status = _text(request_data.get("status")) or "ok"
    if status not in CUSTOMER_STATUSES:
        return None, "Status must be 'preferred', 'ok', or 'shaky'"

    email = _text(request_data.get("email"))
    if email and not _EMAIL_RE.match(email):
        return None, "Enter a valid email address"

    shipping = _clean_address(request_data.get("shipping_address"))
    if not shipping or not shipping["address_line_1"]:
        return None, "Shipping address line 1 is required"

    billing = _clean_address(request_data.get("billing_address"))
    if not billing or not billing["address_line_1"]:
        billing = dict(shipping)

    return {
        "name": name,
        "email": email or None,
        "phone": _text(request_data.get("phone")) or None,
        "status": status,
        "notes": _text(request_data.get("notes")) or None,
        "shipping": shipping,
        "billing": billing,
    }, None


def _serialize_address(row):
    if row is None:
        return None
    return {field: row[field] for field in _ADDRESS_FIELDS}


def _serialize_customer(row, addresses_by_kind=None):
    """One customer in the shape the frontend consumes.

    Addresses are nested as `shipping_address` / `billing_address`; a missing
    kind serializes to None (the list query may load none).
    """
    addresses = addresses_by_kind or {}
    return {
        "id": str(row["id"]),
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "status": row["status"],
        "notes": row["notes"],
        "created_at": _iso(row["created_at"]),
        "updated_at": _iso(row["updated_at"]),
        "shipping_address": _serialize_address(addresses.get("shipping")),
        "billing_address": _serialize_address(addresses.get("billing")),
    }


def _load_addresses(customer_ids):
    """Fetch address rows for the given customers, grouped by kind."""
    ids = [str(customer_id) for customer_id in customer_ids]
    if not ids:
        return {}
    rows = db.query(
        """
        select customer_id, kind, address_line_1, address_line_2, city, state,
               postal_code
        from customer_addresses
        where customer_id = any(%s::uuid[])
        """,
        (ids,),
    )
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row["customer_id"]), {})[row["kind"]] = row
    return grouped


_CUSTOMER_COLUMNS = (
    "id, name, email, phone, status, notes, created_at, updated_at"
)


@app.get("/api/customers")
@login_required
def list_customers():
    pattern = _build_search_pattern(request.args.get("search", ""))

    try:
        sql = f"""
            select {_CUSTOMER_COLUMNS}
            from customers
            where org_id = %s
        """
        params = [g.user["org_id"]]
        if pattern is not None:
            sql += " and (name ilike %s or email ilike %s or phone ilike %s)"
            params.extend([pattern, pattern, pattern])
        sql += " order by name"

        rows = db.query(sql, tuple(params))
        addresses = _load_addresses([row["id"] for row in rows])
        data = [
            _serialize_customer(row, addresses.get(str(row["id"]), {}))
            for row in rows
        ]
        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list customers")
        return {"error": "Unable to list customers"}, 500


@app.get("/api/customers/<customer_id>")
@login_required
def get_customer(customer_id):
    try:
        rows = db.query(
            f"""
            select {_CUSTOMER_COLUMNS}
            from customers
            where id = %s and org_id = %s
            """,
            (customer_id, g.user["org_id"]),
        )
        if not rows:
            return {"error": "Customer not found"}, 404

        customer = rows[0]
        addresses = _load_addresses([customer["id"]])
        return {
            "data": _serialize_customer(
                customer, addresses.get(str(customer["id"]), {})
            )
        }, 200

    except pg_errors.InvalidTextRepresentation:
        # A non-UUID id cannot match any customer.
        return {"error": "Customer not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to retrieve customer")
        return {"error": "Unable to retrieve customer"}, 500


@app.post("/api/customers")
@login_required
@require_role("admin")
def create_customer():
    payload, error = _validate_customer_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                """
                insert into customers
                    (org_id, name, email, phone, status, notes, created_by)
                values (%s, %s, %s, %s, %s::public.customer_status, %s, %s)
                returning id, name, email, phone, status, notes,
                          created_at, updated_at
                """,
                (
                    g.user["org_id"],
                    payload["name"],
                    payload["email"],
                    payload["phone"],
                    payload["status"],
                    payload["notes"],
                    g.user["id"],
                ),
            )
            customer = cur.fetchone()

            for kind in ("shipping", "billing"):
                address = payload[kind]
                cur.execute(
                    """
                    insert into customer_addresses
                        (customer_id, kind, address_line_1, address_line_2,
                         city, state, postal_code, created_by)
                    values (%s, %s::public.customer_address_kind,
                            %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        customer["id"],
                        kind,
                        address["address_line_1"],
                        address["address_line_2"],
                        address["city"],
                        address["state"],
                        address["postal_code"],
                        g.user["id"],
                    ),
                )

        return {
            "message": "Customer created",
            "data": _serialize_customer(
                customer,
                {"shipping": payload["shipping"], "billing": payload["billing"]},
            ),
        }, 201

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to create customer")
        return {"error": "Unable to create customer"}, 502


@app.put("/api/customers/<customer_id>")
@login_required
@require_role("admin")
def update_customer(customer_id):
    payload, error = _validate_customer_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                """
                update customers
                set name = %s,
                    email = %s,
                    phone = %s,
                    status = %s::public.customer_status,
                    notes = %s
                where id = %s and org_id = %s
                returning id, name, email, phone, status, notes,
                          created_at, updated_at
                """,
                (
                    payload["name"],
                    payload["email"],
                    payload["phone"],
                    payload["status"],
                    payload["notes"],
                    customer_id,
                    g.user["org_id"],
                ),
            )
            customer = cur.fetchone()
            if customer is None:
                return {"error": "Customer not found"}, 404

            for kind in ("shipping", "billing"):
                address = payload[kind]
                cur.execute(
                    """
                    insert into customer_addresses
                        (customer_id, kind, address_line_1, address_line_2,
                         city, state, postal_code, created_by)
                    values (%s, %s::public.customer_address_kind,
                            %s, %s, %s, %s, %s, %s)
                    on conflict (customer_id, kind) do update
                    set address_line_1 = excluded.address_line_1,
                        address_line_2 = excluded.address_line_2,
                        city = excluded.city,
                        state = excluded.state,
                        postal_code = excluded.postal_code
                    """,
                    (
                        customer["id"],
                        kind,
                        address["address_line_1"],
                        address["address_line_2"],
                        address["city"],
                        address["state"],
                        address["postal_code"],
                        g.user["id"],
                    ),
                )

        return {
            "message": "Customer updated",
            "data": _serialize_customer(
                customer,
                {"shipping": payload["shipping"], "billing": payload["billing"]},
            ),
        }, 200

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Customer not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update customer")
        return {"error": "Unable to update customer"}, 502


@app.delete("/api/customers/<customer_id>")
@login_required
@require_role("admin")
def delete_customer(customer_id):
    try:
        with db.transaction() as cur:
            cur.execute(
                """
                delete from customers
                where id = %s and org_id = %s
                returning id
                """,
                (customer_id, g.user["org_id"]),
            )
            deleted = cur.fetchone()

        if deleted is None:
            return {"error": "Customer not found"}, 404
        return "", 204

    except pg_errors.ForeignKeyViolation:
        # orders.customer_id is on delete restrict: keep the customer when
        # orders reference it rather than cascading those away.
        return {"error": "Customer has orders and cannot be deleted"}, 409
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Customer not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to delete customer")
        return {"error": "Unable to delete customer"}, 502


# --- Contextual help (C6, GEN-019/020/021/022) --------------------------------
# Default help text ships with the frontend; help_content stores only the
# overrides an organization's admins have written. Everyone in the org reads
# them; only admins write (enforced here, server-side — GEN-020).

HELP_KEY_RE = re.compile(r"^[a-z0-9_-]+(\.[a-z0-9_-]+)*$")
HELP_KEY_MAX_LENGTH = 100
HELP_BODY_MAX_LENGTH = 2000


def _valid_help_key(key):
    return (
        isinstance(key, str)
        and len(key) <= HELP_KEY_MAX_LENGTH
        and HELP_KEY_RE.match(key) is not None
    )


@app.get("/api/help")
@login_required
def list_help():
    """All help overrides for the caller's organization, keyed by help_key."""
    try:
        rows = db.query(
            """
            select help_key, body, updated_at
            from help_content
            where org_id = %s
            order by help_key
            """,
            (g.user["org_id"],),
        )
        data = {
            row["help_key"]: {
                "body": row["body"],
                "updated_at": _iso(row["updated_at"]),
            }
            for row in rows
        }
        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to load help content")
        return {"error": "Unable to load help content"}, 500


@app.put("/api/help/<help_key>")
@login_required
@require_role("admin")
def update_help(help_key):
    """Create or replace one help override (admins only)."""
    if not _valid_help_key(help_key):
        return {"error": "Invalid help key"}, 400

    payload = request.get_json(silent=True) or {}
    body = _text(payload.get("body")) if isinstance(payload, dict) else ""
    if not body:
        return {"error": "Help text is required"}, 400
    if len(body) > HELP_BODY_MAX_LENGTH:
        return {
            "error": f"Help text must be {HELP_BODY_MAX_LENGTH} characters or fewer"
        }, 400

    try:
        rows = db.query(
            """
            insert into help_content (org_id, help_key, body, updated_by)
            values (%s, %s, %s, %s)
            on conflict (org_id, help_key) do update
               set body = excluded.body,
                   updated_by = excluded.updated_by
            returning help_key, body, updated_at
            """,
            (g.user["org_id"], help_key, body, g.user["id"]),
        )
        row = rows[0]
        return {
            "message": "Help updated",
            "data": {
                "key": row["help_key"],
                "body": row["body"],
                "updated_at": _iso(row["updated_at"]),
            },
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update help content")
        return {"error": "Unable to update help content"}, 502


@app.delete("/api/help/<help_key>")
@login_required
@require_role("admin")
def reset_help(help_key):
    """Remove an override so the built-in default shows again (admins only)."""
    if not _valid_help_key(help_key):
        return {"error": "Invalid help key"}, 400

    try:
        db.query(
            "delete from help_content where org_id = %s and help_key = %s",
            (g.user["org_id"], help_key),
        )
        # Idempotent: resetting a key that has no override is not an error.
        return "", 204

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to reset help content")
        return {"error": "Unable to reset help content"}, 502


# --- Field value lists (C6, GEN-012) -------------------------------------------
# Default lists ship with the frontend; value_list_items stores only the lists
# an organization's admins have replaced. Everyone in the org reads them; only
# admins replace or reset them (server-side). Keys use the help-key format.

VALUE_LIST_MAX_ITEMS = 200
VALUE_LIST_VALUE_MAX_LENGTH = 100


def _validate_value_list(payload):
    """Return (values, error) for a PUT body of {"values": [str, ...]}."""
    raw = payload.get("values") if isinstance(payload, dict) else None
    if not isinstance(raw, list):
        return None, "values must be a list of strings"

    values, seen = [], set()
    for item in raw:
        if not isinstance(item, str):
            return None, "values must be a list of strings"
        value = item.strip()
        if not value:
            continue
        if len(value) > VALUE_LIST_VALUE_MAX_LENGTH:
            return None, (
                f"Each value must be {VALUE_LIST_VALUE_MAX_LENGTH} characters or fewer"
            )
        folded = value.casefold()
        if folded in seen:
            continue  # drop duplicates, keeping the first spelling
        seen.add(folded)
        values.append(value)

    if not values:
        return None, "A value list needs at least one value"
    if len(values) > VALUE_LIST_MAX_ITEMS:
        return None, f"A value list can hold at most {VALUE_LIST_MAX_ITEMS} values"
    return values, None


@app.get("/api/value-lists/<list_key>")
@login_required
def get_value_list(list_key):
    """The org's values for one list; customized is false when none are saved."""
    if not _valid_help_key(list_key):
        return {"error": "Invalid value list key"}, 400

    try:
        rows = db.query(
            """
            select value
            from value_list_items
            where org_id = %s and list_key = %s
            order by sort_order
            """,
            (g.user["org_id"], list_key),
        )
        return {
            "data": {
                "key": list_key,
                "values": [row["value"] for row in rows],
                "customized": bool(rows),
            }
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to load value list")
        return {"error": "Unable to load value list"}, 500


@app.put("/api/value-lists/<list_key>")
@login_required
@require_role("admin")
def replace_value_list(list_key):
    """Replace one value list for the caller's org (admins only)."""
    if not _valid_help_key(list_key):
        return {"error": "Invalid value list key"}, 400

    values, error = _validate_value_list(request.get_json(silent=True) or {})
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                "delete from value_list_items where org_id = %s and list_key = %s",
                (g.user["org_id"], list_key),
            )
            for position, value in enumerate(values):
                cur.execute(
                    """
                    insert into value_list_items
                        (org_id, list_key, value, sort_order, updated_by)
                    values (%s, %s, %s, %s, %s)
                    """,
                    (g.user["org_id"], list_key, value, position, g.user["id"]),
                )

        return {
            "message": "Value list updated",
            "data": {"key": list_key, "values": values, "customized": True},
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update value list")
        return {"error": "Unable to update value list"}, 502


@app.delete("/api/value-lists/<list_key>")
@login_required
@require_role("admin")
def reset_value_list(list_key):
    """Remove the org's list so the built-in default applies (admins only)."""
    if not _valid_help_key(list_key):
        return {"error": "Invalid value list key"}, 400

    try:
        db.query(
            "delete from value_list_items where org_id = %s and list_key = %s",
            (g.user["org_id"], list_key),
        )
        return "", 204

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to reset value list")
        return {"error": "Unable to reset value list"}, 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
