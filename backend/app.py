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
import shipment_logic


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
    """Normalize an address object; blank fields become None.

    `region_id` is a UUID rather than free text, so it is kept as given and
    only blanked when it is absent or empty (SHP-004: the region decides which
    shipping options apply to the destination).
    """
    if not isinstance(value, dict):
        return None
    cleaned = {}
    for field in _ADDRESS_FIELDS:
        text = _text(value.get(field))
        cleaned[field] = text or None
    region_id = value.get("region_id")
    cleaned["region_id"] = region_id if isinstance(region_id, str) and region_id else None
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
    address = {field: row[field] for field in _ADDRESS_FIELDS}
    region_id = row.get("region_id") if hasattr(row, "get") else None
    address["region_id"] = str(region_id) if region_id else None
    return address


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
               postal_code, region_id
        from customer_addresses
        where customer_id = any(%s::uuid[])
        """,
        (ids,),
    )
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row["customer_id"]), {})[row["kind"]] = row
    return grouped


def _customer_has_shipment(customer_id, org_id):
    """True when the customer has a shipment (GEN-030).

    A shipped destination must not be rewritten by a later edit to the
    customer master, so a shipping-address change is refused once a shipment
    exists for one of the customer's orders.
    """
    rows = db.query(
        """
        select 1
        from shipments s
        join orders o on o.id = s.order_id
        where o.customer_id = %s and o.org_id = %s
        limit 1
        """,
        (customer_id, org_id),
    )
    return bool(rows)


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
                         city, state, postal_code, region_id, created_by)
                    values (%s, %s::public.customer_address_kind,
                            %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        customer["id"],
                        kind,
                        address["address_line_1"],
                        address["address_line_2"],
                        address["city"],
                        address["state"],
                        address["postal_code"],
                        address["region_id"],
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

    # GEN-030: a shipping address must not change once the customer has a
    # shipment. The shipment keeps its own frozen copy of the destination, so
    # a later master-data edit cannot rewrite where the goods went — but the
    # edit is refused outright rather than silently diverging. Only the
    # shipping address is protected: a billing-address change, or a change to
    # the name, phone, notes or status, stays allowed.
    try:
        stored = _load_addresses([customer_id]).get(str(customer_id), {})
        current_shipping = _serialize_address(stored.get("shipping"))
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503

    if shipment_logic.shipping_address_changed(current_shipping, payload["shipping"]):
        try:
            has_shipment = _customer_has_shipment(customer_id, g.user["org_id"])
        except psycopg.OperationalError:
            return {"error": "Database is unavailable"}, 503
        if has_shipment:
            return {
                "error": "The shipping address cannot be changed after a "
                "shipment has been created"
            }, 409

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
                         city, state, postal_code, region_id, created_by)
                    values (%s, %s::public.customer_address_kind,
                            %s, %s, %s, %s, %s, %s, %s)
                    on conflict (customer_id, kind) do update
                    set address_line_1 = excluded.address_line_1,
                        address_line_2 = excluded.address_line_2,
                        city = excluded.city,
                        state = excluded.state,
                        postal_code = excluded.postal_code,
                        region_id = excluded.region_id
                    """,
                    (
                        customer["id"],
                        kind,
                        address["address_line_1"],
                        address["address_line_2"],
                        address["city"],
                        address["state"],
                        address["postal_code"],
                        address["region_id"],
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


# ===========================================================================
# Shipments (C4) — SHP-001..SHP-014, GEN-030, NB-004
# ===========================================================================

_SHIPMENT_COLUMNS = """
    s.id, s.org_id, s.order_id, s.carrier, s.tracking_number, s.status,
    s.shipped_at, s.estimated_delivery_date, s.delivered_at,
    s.payment_received_at, s.shipping_cost,
    s.destination_address_id, s.destination_address_line_1,
    s.destination_address_line_2, s.destination_city, s.destination_state,
    s.destination_postal_code, s.destination_region_id,
    s.reshipment_of_shipment_id, s.created_at, s.updated_at
"""

# The retention trigger refuses a delete with this SQLSTATE; the API turns it
# into an honest 409 rather than a 500 (SHP-011).
RETENTION_SQLSTATE = "ICE01"


def _shipment_filters(args):
    """Build the WHERE clause and parameters for the shipment list (SHP-007).

    Filters: customer name (DEC-020 glob), destination city, destination
    address, status, shipped date range, expected delivery date range.
    """
    clauses = ["s.org_id = %s"]
    params = [g.user["org_id"]]

    pattern = _build_search_pattern(args.get("customer", ""))
    if pattern is not None:
        clauses.append("c.name ilike %s")
        params.append(pattern)

    city = _text(args.get("city"))
    if city:
        clauses.append("s.destination_city ilike %s")
        params.append(f"%{city}%")

    address = _text(args.get("address"))
    if address:
        clauses.append(
            "(s.destination_address_line_1 ilike %s "
            "or s.destination_address_line_2 ilike %s)"
        )
        params.extend([f"%{address}%", f"%{address}%"])

    status = _text(args.get("status"))
    if status:
        clauses.append("s.status = %s::public.shipment_status")
        params.append(status)

    for column, arg in (
        ("s.shipped_at", "shipped_from"),
        ("s.shipped_at", "shipped_to"),
        ("s.estimated_delivery_date", "expected_from"),
        ("s.estimated_delivery_date", "expected_to"),
    ):
        value = _text(args.get(arg))
        if not value:
            continue
        if arg.endswith("_from"):
            clauses.append(f"{column} >= %s")
        else:
            clauses.append(f"{column} <= %s")
        params.append(value)

    return " and ".join(clauses), tuple(params)


def _load_shipment_boxes(shipment_ids):
    """Boxes for the given shipments, with their method and vendor names."""
    ids = [str(shipment_id) for shipment_id in shipment_ids]
    if not ids:
        return {}
    rows = db.query(
        """
        select b.id, b.shipment_id, b.box_number, b.shipping_method_id,
               b.shipping_vendor_id, b.shipping_cost, b.notes,
               m.name as shipping_method_name,
               v.name as shipping_vendor_name,
               v.rating as shipping_vendor_rating
        from shipment_boxes b
        join shipping_methods m on m.id = b.shipping_method_id
        join shipping_vendors v on v.id = b.shipping_vendor_id
        where b.shipment_id = any(%s::uuid[])
        order by b.shipment_id, b.box_number
        """,
        (ids,),
    )
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row["shipment_id"]), []).append(row)
    return grouped


def _load_shipment_events(shipment_ids):
    """The activity history for the given shipments, newest last (NB-004)."""
    ids = [str(shipment_id) for shipment_id in shipment_ids]
    if not ids:
        return {}
    rows = db.query(
        """
        select id, shipment_id, status, location, notes, occurred_at, created_by
        from shipment_events
        where shipment_id = any(%s::uuid[])
        order by shipment_id, occurred_at desc, created_at desc
        """,
        (ids,),
    )
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row["shipment_id"]), []).append(row)
    return grouped


def _load_loss_damage(shipment_ids):
    """Lost and damaged box records for the given shipments (SHP-008)."""
    ids = [str(shipment_id) for shipment_id in shipment_ids]
    if not ids:
        return {}
    rows = db.query(
        """
        select l.id, l.shipment_id, l.shipment_box_id, l.problem_type,
               l.description, l.shipping_vendor_id, l.cost, l.ticket_id,
               l.reported_at, v.name as shipping_vendor_name,
               t.ticket_number
        from shipment_loss_damage l
        join shipping_vendors v on v.id = l.shipping_vendor_id
        left join trouble_tickets t on t.id = l.ticket_id
        where l.shipment_id = any(%s::uuid[])
        order by l.reported_at desc
        """,
        (ids,),
    )
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row["shipment_id"]), []).append(row)
    return grouped


@app.get("/api/shipments")
@login_required
def list_shipments():
    """List the caller's organization's shipments (SHP-001, SHP-007)."""
    where, params = _shipment_filters(request.args)

    try:
        rows = db.query(
            f"""
            select {_SHIPMENT_COLUMNS},
                   o.order_number, c.id as customer_id, c.name as customer_name
            from shipments s
            join orders o on o.id = s.order_id
            join customers c on c.id = o.customer_id
            where {where}
            order by s.created_at desc
            """,
            params,
        )

        boxes = _load_shipment_boxes([row["id"] for row in rows])
        data = []
        for row in rows:
            shipment = shipment_logic.serialize_shipment(row)
            shipment["order_number"] = row["order_number"]
            shipment["customer_id"] = str(row["customer_id"])
            shipment["customer_name"] = row["customer_name"]
            shipment["box_count"] = len(boxes.get(str(row["id"]), []))
            data.append(shipment)

        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list shipments")
        return {"error": "Unable to list shipments"}, 500


@app.get("/api/shipments/<shipment_id>")
@login_required
def get_shipment(shipment_id):
    """One shipment with its boxes, activity history and loss/damage records."""
    try:
        rows = db.query(
            f"""
            select {_SHIPMENT_COLUMNS},
                   o.order_number, o.status as order_status,
                   c.id as customer_id, c.name as customer_name
            from shipments s
            join orders o on o.id = s.order_id
            join customers c on c.id = o.customer_id
            where s.id = %s and s.org_id = %s
            """,
            (shipment_id, g.user["org_id"]),
        )
        if not rows:
            return {"error": "Shipment not found"}, 404

        row = rows[0]
        shipment = shipment_logic.serialize_shipment(row)
        shipment["order_number"] = row["order_number"]
        shipment["order_status"] = row["order_status"]
        shipment["customer_id"] = str(row["customer_id"])
        shipment["customer_name"] = row["customer_name"]

        key = str(row["id"])
        box_rows = _load_shipment_boxes([row["id"]]).get(key, [])
        shipment["box_count"] = len(box_rows)
        shipment["boxes"] = [shipment_logic.serialize_box(b) for b in box_rows]
        shipment["events"] = [
            shipment_logic.serialize_event(e)
            for e in _load_shipment_events([row["id"]]).get(key, [])
        ]
        shipment["loss_damage"] = [
            shipment_logic.serialize_loss_damage(l)
            for l in _load_loss_damage([row["id"]]).get(key, [])
        ]

        return {"data": shipment}, 200

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Shipment not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to retrieve shipment")
        return {"error": "Unable to retrieve shipment"}, 500


@app.post("/api/shipments")
@login_required
@require_role("admin")
def create_shipment():
    """Create a shipment with its boxes (SHP-002, SHP-003).

    The shipping cost is derived from the maintained rates, never taken from
    the client. No inventory is consumed here: consuming order reservations
    belongs to C3, which owns the reservation records this module records the
    shipped quantities against.
    """
    payload, error = shipment_logic.validate_create_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            # The order and its destination. 404 when the order is unknown or
            # belongs to another organization.
            cur.execute(
                """
                select o.id, o.customer_id, o.order_number,
                       a.id as address_id, a.address_line_1, a.address_line_2,
                       a.city, a.state, a.postal_code, a.region_id
                from orders o
                join customers c on c.id = o.customer_id
                left join customer_addresses a
                       on a.customer_id = c.id and a.kind = 'shipping'
                where o.id = %s and o.org_id = %s
                """,
                (payload["order_id"], g.user["org_id"]),
            )
            order = cur.fetchone()
            if order is None:
                return {"error": "Order not found"}, 404

            # The order lines being shipped, so a box may only carry lines of
            # this order and no more than the line holds.
            cur.execute(
                """
                select oi.id, oi.quantity,
                       coalesce(
                         (select sum(sbi.quantity)
                            from shipment_box_items sbi
                            join shipment_boxes sb on sb.id = sbi.shipment_box_id
                            join shipments s on s.id = sb.shipment_id
                           where sbi.order_item_id = oi.id
                             and s.order_id = %s),
                         0
                       ) as already_shipped
                from order_items oi
                where oi.order_id = %s
                """,
                (order["id"], order["id"]),
            )
            order_items = {
                str(item["id"]): item for item in cur.fetchall()
            }

            region_id = order["region_id"]
            total_cost = 0.0
            box_rows = []

            for box in payload["boxes"]:
                # The method and the vendor must belong to the caller's org,
                # carry the same shipping type (the authorization rule), and
                # both be valid for the destination region.
                cur.execute(
                    """
                    select m.id as method_id, m.shipping_type as method_type,
                           m.region_id as method_region,
                           v.id as vendor_id, v.shipping_type as vendor_type,
                           v.region_id as vendor_region
                    from shipping_methods m
                    join shipping_vendors v on v.id = %s
                    where m.id = %s and m.org_id = %s and v.org_id = %s
                    """,
                    (
                        box["shipping_vendor_id"],
                        box["shipping_method_id"],
                        g.user["org_id"],
                        g.user["org_id"],
                    ),
                )
                pairing = cur.fetchone()
                if pairing is None:
                    return {
                        "error": "A box names a shipping method or vendor that "
                        "does not exist"
                    }, 400

                if pairing["method_type"] != pairing["vendor_type"]:
                    return {
                        "error": "The shipping vendor is not authorized for "
                        "that shipping method"
                    }, 400

                if region_id is not None and (
                    pairing["method_region"] != region_id
                    or pairing["vendor_region"] != region_id
                ):
                    return {
                        "error": "The shipping method and vendor are not "
                        "valid for the destination region"
                    }, 400

                # The rate is the authorization record and the price.
                cur.execute(
                    """
                    select r.rate
                    from shipping_rates r
                    where r.shipping_vendor_id = %s
                      and r.shipping_method_id = %s
                      and r.region_id = %s
                      and r.org_id = %s
                      and r.is_active
                      and r.effective_from <= current_date
                    order by r.effective_from desc
                    limit 1
                    """,
                    (
                        pairing["vendor_id"],
                        pairing["method_id"],
                        region_id,
                        g.user["org_id"],
                    ),
                )
                rate_row = cur.fetchone()
                if rate_row is None:
                    return {
                        "error": "No shipping rate is maintained for that "
                        "method, vendor and region"
                    }, 400

                box_cost = float(rate_row["rate"])
                total_cost += box_cost

                for item in box["items"]:
                    order_item = order_items.get(item["order_item_id"])
                    if order_item is None:
                        return {
                            "error": "A box names an order line that does not "
                            "belong to this order"
                        }, 400

                    remaining = int(order_item["quantity"]) - int(
                        order_item["already_shipped"]
                    )
                    if item["quantity"] > remaining:
                        return {
                            "error": "A box ships more of an order line than "
                            "the order has left"
                        }, 400

                box_rows.append((box, box_cost))

            # A reshipment must point at a shipment of the same order.
            if payload["reshipment_of_shipment_id"]:
                cur.execute(
                    """
                    select id from shipments
                    where id = %s and order_id = %s and org_id = %s
                    """,
                    (
                        payload["reshipment_of_shipment_id"],
                        order["id"],
                        g.user["org_id"],
                    ),
                )
                if cur.fetchone() is None:
                    return {
                        "error": "The original shipment was not found on this order"
                    }, 400

            cur.execute(
                """
                insert into shipments
                    (org_id, order_id, carrier, tracking_number, status,
                     estimated_delivery_date,
                     destination_address_id, destination_address_line_1,
                     destination_address_line_2, destination_city,
                     destination_state, destination_postal_code,
                     destination_region_id, shipping_cost,
                     reshipment_of_shipment_id, created_by)
                values (%s, %s, %s, %s, 'packed', %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                returning id
                """,
                (
                    g.user["org_id"],
                    order["id"],
                    payload["carrier"],
                    payload["tracking_number"],
                    payload["estimated_delivery_date"],
                    order["address_id"],
                    order["address_line_1"],
                    order["address_line_2"],
                    order["city"],
                    order["state"],
                    order["postal_code"],
                    region_id,
                    total_cost,
                    payload["reshipment_of_shipment_id"],
                    g.user["id"],
                ),
            )
            shipment_id = cur.fetchone()["id"]

            for box_number, (box, box_cost) in enumerate(box_rows, start=1):
                cur.execute(
                    """
                    insert into shipment_boxes
                        (shipment_id, box_number, shipping_method_id,
                         shipping_vendor_id, shipping_cost, notes, created_by)
                    values (%s, %s, %s, %s, %s, %s, %s)
                    returning id
                    """,
                    (
                        shipment_id,
                        box_number,
                        box["shipping_method_id"],
                        box["shipping_vendor_id"],
                        box_cost,
                        box["notes"],
                        g.user["id"],
                    ),
                )
                box_id = cur.fetchone()["id"]
                for item in box["items"]:
                    cur.execute(
                        """
                        insert into shipment_box_items
                            (shipment_box_id, order_item_id, quantity)
                        values (%s, %s, %s)
                        """,
                        (box_id, item["order_item_id"], item["quantity"]),
                    )

            # The activity history starts with a row, so a shipment is never
            # without a visible history (NB-004).
            cur.execute(
                """
                insert into shipment_events
                    (shipment_id, status, notes, created_by)
                values (%s, 'packed', 'Shipment created', %s)
                """,
                (shipment_id, g.user["id"]),
            )

        return {"message": "Shipment created", "data": {"id": str(shipment_id)}}, 201

    except pg_errors.UniqueViolation:
        return {"error": "That tracking number is already in use"}, 409
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Order not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to create shipment")
        return {"error": "Unable to create shipment"}, 502


@app.put("/api/shipments/<shipment_id>")
@login_required
def update_shipment(shipment_id):
    """Update a shipment's status and details.

    An admin may apply any allowed transition. A member may only acknowledge
    receipt or report a delay (DEC-002, DEC-022).
    """
    payload, error = shipment_logic.validate_update_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        current = db.query(
            """
            select status from shipments where id = %s and org_id = %s
            """,
            (shipment_id, g.user["org_id"]),
        )
        if not current:
            return {"error": "Shipment not found"}, 404

        current_status = current[0]["status"]
        role = g.user["role"]

        # A member may acknowledge receipt or report a delay, and nothing
        # else (DEC-002, DEC-022).
        if role != "admin":
            if set(payload) - {"status", "notes"}:
                return {
                    "error": "You do not have permission to perform this action"
                }, 403
            if "status" in payload:
                if not shipment_logic.can_transition(
                    current_status, payload["status"]
                ):
                    return {
                        "error": "A shipment cannot move from "
                        f"'{current_status}' to '{payload['status']}'. "
                        "Allowed next: "
                        f"{shipment_logic.describe_transitions(current_status)}"
                    }, 400
                if payload["status"] not in shipment_logic.MEMBER_SETTABLE_STATUSES:
                    return {
                        "error": "You do not have permission to perform this action"
                    }, 403
        elif "status" in payload and not shipment_logic.can_transition(
            current_status, payload["status"]
        ):
            return {
                "error": "A shipment cannot move from "
                f"'{current_status}' to '{payload['status']}'. "
                "Allowed next: "
                f"{shipment_logic.describe_transitions(current_status)}"
            }, 400

        sets = []
        params = []
        for field in (
            "tracking_number",
            "carrier",
            "estimated_delivery_date",
        ):
            if field in payload:
                sets.append(f"{field} = %s")
                params.append(payload[field])
        if "status" in payload:
            sets.append("status = %s::public.shipment_status")
            params.append(payload["status"])

        params.extend([shipment_id, g.user["org_id"]])

        with db.transaction() as cur:
            cur.execute(
                f"""
                update shipments
                   set {", ".join(sets)}
                 where id = %s and org_id = %s
                returning id, status
                """,
                tuple(params),
            )
            updated = cur.fetchone()
            if updated is None:
                return {"error": "Shipment not found"}, 404

            # Every change is an entry in the activity history (NB-004).
            if "status" in payload:
                cur.execute(
                    """
                    insert into shipment_events
                        (shipment_id, status, notes, created_by)
                    values (%s, %s::public.shipment_status, %s, %s)
                    """,
                    (
                        shipment_id,
                        payload["status"],
                        payload.get("notes") or f"Status set to {payload['status']}",
                        g.user["id"],
                    ),
                )

        return {"message": "Shipment updated"}, 200

    except pg_errors.UniqueViolation:
        return {"error": "That tracking number is already in use"}, 409
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Shipment not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update shipment")
        return {"error": "Unable to update shipment"}, 502


@app.post("/api/shipments/<shipment_id>/events")
@login_required
def add_shipment_event(shipment_id):
    """Append an entry to a shipment's activity history (NB-004).

    A member may append a note (an acknowledgement); an admin may record a
    status event as well.
    """
    payload, error = shipment_logic.validate_event_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    role = g.user["role"]
    if role != "admin" and payload["status"]:
        return {
            "error": "You do not have permission to perform this action"
        }, 403

    try:
        exists = db.query(
            "select id from shipments where id = %s and org_id = %s",
            (shipment_id, g.user["org_id"]),
        )
        if not exists:
            return {"error": "Shipment not found"}, 404

        with db.transaction() as cur:
            if payload["status"]:
                cur.execute(
                    """
                    update shipments
                       set status = %s::public.shipment_status
                     where id = %s and org_id = %s
                    """,
                    (payload["status"], shipment_id, g.user["org_id"]),
                )

            cur.execute(
                """
                insert into shipment_events
                    (shipment_id, status, location, notes, created_by)
                values (
                    %s,
                    coalesce(%s::public.shipment_status,
                             (select status from shipments where id = %s)),
                    %s, %s, %s
                )
                returning id, status, location, notes, occurred_at, created_by
                """,
                (
                    shipment_id,
                    payload["status"],
                    shipment_id,
                    payload["location"],
                    payload["notes"],
                    g.user["id"],
                ),
            )
            event = cur.fetchone()

        return {
            "message": "Event added",
            "data": shipment_logic.serialize_event(event),
        }, 201

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Shipment not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to add shipment event")
        return {"error": "Unable to add shipment event"}, 502


@app.post("/api/shipments/<shipment_id>/loss-damage")
@login_required
@require_role("admin")
def record_loss_damage(shipment_id):
    """Record a lost or damaged box and open a trouble ticket (SHP-008/009).

    The ticket is the minimal slice C5 asks for: a stored trouble ticket
    linked to the shipment, so the problem is not lost before the ticket
    module formalizes its fields and lifecycle.
    """
    payload, error = shipment_logic.validate_loss_damage_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                """
                select s.id, s.order_id, o.order_number, c.name as customer_name
                from shipments s
                join orders o on o.id = s.order_id
                join customers c on c.id = o.customer_id
                where s.id = %s and s.org_id = %s
                """,
                (shipment_id, g.user["org_id"]),
            )
            shipment = cur.fetchone()
            if shipment is None:
                return {"error": "Shipment not found"}, 404

            # The vendor must belong to the caller's organization.
            cur.execute(
                """
                select id, name from shipping_vendors
                where id = %s and org_id = %s
                """,
                (payload["shipping_vendor_id"], g.user["org_id"]),
            )
            vendor = cur.fetchone()
            if vendor is None:
                return {"error": "Shipping vendor not found"}, 404

            cur.execute(
                """
                insert into shipment_loss_damage
                    (shipment_id, shipment_box_id, problem_type, description,
                     shipping_vendor_id, cost, reported_by)
                values (%s, %s, %s::public.shipment_loss_damage_type, %s,
                        %s, %s, %s)
                returning id, shipment_id, shipment_box_id, problem_type,
                          description, shipping_vendor_id, cost, ticket_id,
                          reported_at
                """,
                (
                    shipment_id,
                    payload["shipment_box_id"],
                    payload["problem_type"],
                    payload["description"],
                    payload["shipping_vendor_id"],
                    payload["cost"],
                    g.user["id"],
                ),
            )
            loss = cur.fetchone()

            # SHP-009: notify Trouble Ticket Management for each lost or
            # damaged shipment. One ticket per loss/damage record.
            cur.execute(
                """
                insert into trouble_tickets
                    (org_id, order_id, shipment_id, title, description,
                     priority, status, created_by)
                values (%s, %s, %s, %s, %s, 'medium', 'open', %s)
                returning id, ticket_number
                """,
                (
                    g.user["org_id"],
                    shipment["order_id"],
                    shipment_id,
                    f"{payload['problem_type'].capitalize()} box on shipment "
                    f"{shipment['order_number']}",
                    f"{payload['description']} (vendor: {vendor['name']})",
                    g.user["id"],
                ),
            )
            ticket = cur.fetchone()

            cur.execute(
                """
                update shipment_loss_damage
                   set ticket_id = %s
                 where id = %s
                """,
                (ticket["id"], loss["id"]),
            )
            loss["ticket_id"] = ticket["id"]

        loss["shipping_vendor_name"] = vendor["name"]
        loss["ticket_number"] = ticket["ticket_number"]

        return {
            "message": "Loss or damage recorded",
            "data": shipment_logic.serialize_loss_damage(loss),
        }, 201

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Shipment not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to record shipment loss or damage")
        return {"error": "Unable to record shipment loss or damage"}, 502


# ===========================================================================
# Shipping catalogue (C4) — SHP-004/005/006
# ===========================================================================

# The columns each collection exposes, and the table it reads. regions is
# global; the rest are scoped to the caller's organization.
_CATALOGUE_SPEC = {
    "regions": {
        "table": "regions",
        "alias": "",
        "columns": "id, name, description, sort_order, is_active, "
        "created_at, updated_at",
        "region_name": "name as region_name",
        "joins": "",
        "order": "sort_order, name",
        "org_scoped": False,
    },
    "methods": {
        "table": "shipping_methods",
        "alias": "m",
        "columns": "m.id, m.name, m.shipping_type, m.region_id, m.description, "
        "m.is_active, m.created_at, m.updated_at",
        "region_name": "r.name as region_name",
        "joins": "join regions r on r.id = m.region_id",
        "order": "m.name",
        "org_scoped": True,
    },
    "vendors": {
        "table": "shipping_vendors",
        "alias": "v",
        "columns": "v.id, v.name, v.shipping_type, v.region_id, v.rating, "
        "v.is_active, v.created_at, v.updated_at",
        "region_name": "r.name as region_name",
        "joins": "join regions r on r.id = v.region_id",
        "order": "v.name",
        "org_scoped": True,
    },
    "rates": {
        "table": "shipping_rates",
        "alias": "s",
        "columns": "s.id, s.shipping_vendor_id, s.shipping_method_id, "
        "s.region_id, s.rate, s.effective_from, s.is_active, "
        "s.created_at, s.updated_at",
        "region_name": "r.name as region_name",
        "joins": "join regions r on r.id = s.region_id",
        "order": "r.name, s.effective_from desc",
        "org_scoped": True,
    },
}


def _catalogue_scope(collection):
    """The WHERE fragment and parameters that scope a catalogue read."""
    spec = _CATALOGUE_SPEC[collection]
    if not spec["org_scoped"]:
        return "", ()
    alias = f"{spec['alias']}." if spec["alias"] else ""
    return f" where {alias}org_id = %s", (g.user["org_id"],)


@app.get("/api/shipping/<collection>")
@login_required
def list_catalogue(collection):
    """List a maintained shipping catalogue collection.

    Every role may read; the org-scoped collections only ever show the
    caller's own organization.
    """
    if collection not in _CATALOGUE_SPEC:
        return {"error": "Unknown catalogue"}, 404

    spec = _CATALOGUE_SPEC[collection]
    scope, params = _catalogue_scope(collection)

    try:
        rows = db.query(
            f"""
            select {spec["columns"]}, {spec["region_name"]}
            from {spec["table"]} {spec["alias"]}
            {spec["joins"]}
            {scope}
            order by {spec["order"]}
            """,
            params,
        )
        data = [
            shipment_logic.serialize_catalogue_row(collection, row) for row in rows
        ]
        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list %s", collection)
        return {"error": f"Unable to list {collection}"}, 500


@app.post("/api/shipping/<collection>")
@login_required
@require_role("admin")
def create_catalogue_entry(collection):
    """Add an entry to a maintained shipping catalogue."""
    if collection not in _CATALOGUE_SPEC:
        return {"error": "Unknown catalogue"}, 404

    payload, error = shipment_logic.validate_catalogue_payload(
        collection, request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    spec = _CATALOGUE_SPEC[collection]

    try:
        with db.transaction() as cur:
            if collection == "regions":
                cur.execute(
                    """
                    insert into regions (name, description, sort_order, is_active,
                                         created_by)
                    values (%s, %s,
                            coalesce((select max(sort_order) + 1 from regions), 0),
                            %s, %s)
                    returning id, name, description, sort_order, is_active,
                              created_at, updated_at
                    """,
                    (
                        payload["name"],
                        payload["description"],
                        payload["is_active"],
                        g.user["id"],
                    ),
                )
            elif collection == "methods":
                cur.execute(
                    """
                    insert into shipping_methods
                        (org_id, region_id, name, shipping_type, description,
                         is_active, created_by)
                    values (%s, %s, %s, %s, %s, %s, %s)
                    returning id, name, shipping_type, region_id, description,
                              is_active, created_at, updated_at
                    """,
                    (
                        g.user["org_id"],
                        payload["region_id"],
                        payload["name"],
                        payload["shipping_type"],
                        payload["description"],
                        payload["is_active"],
                        g.user["id"],
                    ),
                )
            elif collection == "vendors":
                cur.execute(
                    """
                    insert into shipping_vendors
                        (org_id, region_id, name, shipping_type, rating,
                         is_active, created_by)
                    values (%s, %s, %s, %s, %s::public.vendor_rating, %s, %s)
                    returning id, name, shipping_type, region_id, rating,
                              is_active, created_at, updated_at
                    """,
                    (
                        g.user["org_id"],
                        payload["region_id"],
                        payload["name"],
                        payload["shipping_type"],
                        payload["rating"],
                        payload["is_active"],
                        g.user["id"],
                    ),
                )
            else:
                cur.execute(
                    """
                    insert into shipping_rates
                        (org_id, shipping_vendor_id, shipping_method_id, region_id,
                         rate, effective_from, is_active, created_by)
                    values (%s, %s, %s, %s, %s,
                            coalesce(%s::date, current_date), %s, %s)
                    returning id, shipping_vendor_id, shipping_method_id, region_id,
                              rate, effective_from, is_active, created_at,
                              updated_at
                    """,
                    (
                        g.user["org_id"],
                        payload["shipping_vendor_id"],
                        payload["shipping_method_id"],
                        payload["region_id"],
                        payload["rate"],
                        payload["effective_from"],
                        payload["is_active"],
                        g.user["id"],
                    ),
                )
            row = cur.fetchone()

        return {
            "message": "Entry created",
            "data": shipment_logic.serialize_catalogue_row(collection, row),
        }, 201

    except pg_errors.UniqueViolation:
        return {"error": f"A {collection[:-1]} with that name already exists"}, 409
    except pg_errors.ForeignKeyViolation:
        return {"error": "That region or shipping entry does not exist"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to create %s entry", collection)
        return {"error": f"Unable to create {collection[:-1]}"}, 502


@app.put("/api/shipping/<collection>/<entry_id>")
@login_required
@require_role("admin")
def update_catalogue_entry(collection, entry_id):
    """Update a maintained shipping catalogue entry."""
    if collection not in _CATALOGUE_SPEC:
        return {"error": "Unknown catalogue"}, 404

    payload, error = shipment_logic.validate_catalogue_payload(
        collection, request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            if collection == "regions":
                cur.execute(
                    """
                    update regions
                       set name = %s, description = %s, is_active = %s
                     where id = %s
                    returning id, name, description, sort_order, is_active,
                              created_at, updated_at
                    """,
                    (
                        payload["name"],
                        payload["description"],
                        payload["is_active"],
                        entry_id,
                    ),
                )
            elif collection == "methods":
                cur.execute(
                    """
                    update shipping_methods
                       set name = %s, shipping_type = %s, region_id = %s,
                           description = %s, is_active = %s
                     where id = %s and org_id = %s
                    returning id, name, shipping_type, region_id, description,
                              is_active, created_at, updated_at
                    """,
                    (
                        payload["name"],
                        payload["shipping_type"],
                        payload["region_id"],
                        payload["description"],
                        payload["is_active"],
                        entry_id,
                        g.user["org_id"],
                    ),
                )
            elif collection == "vendors":
                cur.execute(
                    """
                    update shipping_vendors
                       set name = %s, shipping_type = %s, region_id = %s,
                           rating = %s::public.vendor_rating, is_active = %s
                     where id = %s and org_id = %s
                    returning id, name, shipping_type, region_id, rating,
                              is_active, created_at, updated_at
                    """,
                    (
                        payload["name"],
                        payload["shipping_type"],
                        payload["region_id"],
                        payload["rating"],
                        payload["is_active"],
                        entry_id,
                        g.user["org_id"],
                    ),
                )
            else:
                cur.execute(
                    """
                    update shipping_rates
                       set shipping_vendor_id = %s, shipping_method_id = %s,
                           region_id = %s, rate = %s,
                           effective_from = coalesce(%s::date, current_date),
                           is_active = %s
                     where id = %s and org_id = %s
                    returning id, shipping_vendor_id, shipping_method_id, region_id,
                              rate, effective_from, is_active, created_at,
                              updated_at
                    """,
                    (
                        payload["shipping_vendor_id"],
                        payload["shipping_method_id"],
                        payload["region_id"],
                        payload["rate"],
                        payload["effective_from"],
                        payload["is_active"],
                        entry_id,
                        g.user["org_id"],
                    ),
                )
            row = cur.fetchone()

        if row is None:
            return {"error": "Entry not found"}, 404

        return {
            "message": "Entry updated",
            "data": shipment_logic.serialize_catalogue_row(collection, row),
        }, 200

    except pg_errors.UniqueViolation:
        return {"error": f"A {collection[:-1]} with that name already exists"}, 409
    except pg_errors.ForeignKeyViolation:
        return {"error": "That region or shipping entry does not exist"}, 404
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Entry not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update %s entry", collection)
        return {"error": f"Unable to update {collection[:-1]}"}, 502


@app.delete("/api/shipping/<collection>/<entry_id>")
@login_required
@require_role("admin")
def delete_catalogue_entry(collection, entry_id):
    """Remove an entry from a maintained shipping catalogue.

    An entry that is referenced — a rate's method, a box's vendor — is kept
    and reported as 409, so history is never orphaned.
    """
    if collection not in _CATALOGUE_SPEC:
        return {"error": "Unknown catalogue"}, 404

    spec = _CATALOGUE_SPEC[collection]
    # The delete statement has no table alias, so the scope names the column
    # directly rather than through the listing's alias.
    scope_sql = "and org_id = %s" if spec["org_scoped"] else ""
    scope_params = (g.user["org_id"],) if spec["org_scoped"] else ()

    try:
        rows = db.query(
            f"""
            delete from {spec["table"]}
            where id = %s {scope_sql}
            returning id
            """,
            (entry_id, *scope_params),
        )
        if not rows:
            return {"error": "Entry not found"}, 404
        return "", 204

    except pg_errors.ForeignKeyViolation:
        return {
            "error": "That entry is in use and cannot be deleted. "
            "Retire it instead by marking it inactive."
        }, 409
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Entry not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to delete %s entry", collection)
        return {"error": f"Unable to delete {collection[:-1]}"}, 502


@app.get("/api/shipping/options")
@login_required
def shipping_options():
    """The shipping options valid for a destination (SHP-004/005/006).

    A method is offered when the caller's organization maintains an active
    rate for it with an active vendor of the same shipping type, in the
    destination region, effective today or earlier.
    """
    region_id = _text(request.args.get("region_id")) or None
    customer_id = _text(request.args.get("customer_id")) or None

    if region_id is None and customer_id:
        try:
            addresses = db.query(
                """
                select region_id from customer_addresses
                where customer_id = %s and kind = 'shipping'
                """,
                (customer_id,),
            )
        except psycopg.OperationalError:
            return {"error": "Database is unavailable"}, 503
        if addresses and addresses[0]["region_id"]:
            region_id = str(addresses[0]["region_id"])

    try:
        rows = db.query(
            """
            select r.id as rate_id, r.rate,
                   m.id as method_id, m.name as method_name,
                   m.shipping_type,
                   v.id as vendor_id, v.name as vendor_name, v.rating,
                   reg.id as region_id, reg.name as region_name
            from shipping_rates r
            join shipping_methods m on m.id = r.shipping_method_id
            join shipping_vendors v on v.id = r.shipping_vendor_id
            join regions reg on reg.id = r.region_id
            where r.org_id = %s
              and r.is_active and m.is_active and v.is_active
              and m.shipping_type = v.shipping_type
              and r.effective_from <= current_date
              and (%s::uuid is null or r.region_id = %s::uuid)
            order by reg.name, m.name, v.name
            """,
            (g.user["org_id"], region_id, region_id),
        )

        data = [
            {
                "rate_id": str(row["rate_id"]),
                "rate": float(row["rate"]),
                "shipping_method_id": str(row["method_id"]),
                "shipping_method_name": row["method_name"],
                "shipping_type": row["shipping_type"],
                "shipping_vendor_id": str(row["vendor_id"]),
                "shipping_vendor_name": row["vendor_name"],
                "vendor_rating": row["rating"],
                "region_id": str(row["region_id"]),
                "region_name": row["region_name"],
            }
            for row in rows
        ]
        return {"data": data, "region_id": region_id}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list shipping options")
        return {"error": "Unable to list shipping options"}, 500


# ===========================================================================
# Shipment reports (C4) — SHP-012/013/014
#
# JSON endpoints now; the print and preview facility lands with C6, which
# owns the shared printing facility.
# ===========================================================================


@app.get("/api/reports/shipments/ready-to-ship")
@login_required
def report_ready_to_ship():
    """Active orders ready for shipment (SHP-012)."""
    try:
        rows = db.query(
            """
            select o.id, o.order_number, o.status,
                   c.id as customer_id, c.name as customer_name,
                   coalesce(
                     (select sum(oi.line_total) from order_items oi
                       where oi.order_id = o.id),
                     0
                   ) as order_total
            from orders o
            join customers c on c.id = o.customer_id
            where o.org_id = %s
              and o.status = 'ready_to_ship'
              and not exists (
                select 1 from shipments s where s.order_id = o.id
              )
            order by o.order_number
            """,
            (g.user["org_id"],),
        )
        return {
            "data": [
                {
                    "order_id": str(row["id"]),
                    "order_number": row["order_number"],
                    "customer_name": row["customer_name"],
                    "order_total": float(row["order_total"]),
                }
                for row in rows
            ]
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the ready-to-ship report")
        return {"error": "Unable to build the ready-to-ship report"}, 500


@app.get("/api/reports/shipments/shipped-not-delivered")
@login_required
def report_shipped_not_delivered():
    """Active orders shipped but not yet delivered (SHP-013)."""
    shipped_from = _text(request.args.get("shipped_from"))
    shipped_to = _text(request.args.get("shipped_to"))

    clauses = [
        "s.org_id = %s",
        "s.delivered_at is null",
        "s.status in ('shipped', 'in_transit', 'delayed')",
    ]
    params = [g.user["org_id"]]

    if shipped_from:
        clauses.append("s.shipped_at >= %s")
        params.append(shipped_from)
    if shipped_to:
        clauses.append("s.shipped_at <= %s")
        params.append(shipped_to)

    try:
        rows = db.query(
            f"""
            select s.id, s.order_id, s.status, s.tracking_number, s.shipped_at,
                   s.estimated_delivery_date,
                   o.order_number, c.name as customer_name,
                   s.destination_city, s.destination_state
            from shipments s
            join orders o on o.id = s.order_id
            join customers c on c.id = o.customer_id
            where {" and ".join(clauses)}
            order by s.shipped_at nulls last, o.order_number
            """,
            tuple(params),
        )
        return {
            "data": [
                {
                    "shipment_id": str(row["id"]),
                    "order_id": str(row["order_id"]),
                    "order_number": row["order_number"],
                    "customer_name": row["customer_name"],
                    "status": row["status"],
                    "tracking_number": row["tracking_number"],
                    "shipped_at": _iso(row["shipped_at"]),
                    "estimated_delivery_date": shipment_logic.format_date(
                        row["estimated_delivery_date"]
                    ),
                    "destination_city": row["destination_city"],
                    "destination_state": row["destination_state"],
                }
                for row in rows
            ]
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the shipped-not-delivered report")
        return {"error": "Unable to build the shipped-not-delivered report"}, 500


@app.get("/api/reports/shipments/lost-damaged")
@login_required
def report_lost_damaged():
    """Lost and damaged shipments during a period (SHP-014)."""
    period_from = _text(request.args.get("from"))
    period_to = _text(request.args.get("to"))

    if period_from and period_to and period_from > period_to:
        return {"error": "The start of the period must not be after its end"}, 400

    clauses = ["s.org_id = %s"]
    params = [g.user["org_id"]]

    if period_from:
        clauses.append("l.reported_at >= %s")
        params.append(period_from)
    if period_to:
        clauses.append("l.reported_at <= %s")
        params.append(period_to)

    try:
        rows = db.query(
            f"""
            select l.id, l.problem_type, l.description, l.cost, l.reported_at,
                   l.shipment_id, v.name as vendor_name,
                   o.order_number, c.name as customer_name
            from shipment_loss_damage l
            join shipments s on s.id = l.shipment_id
            join shipping_vendors v on v.id = l.shipping_vendor_id
            join orders o on o.id = s.order_id
            join customers c on c.id = o.customer_id
            where {" and ".join(clauses)}
            order by l.reported_at desc
            """,
            tuple(params),
        )

        totals = {"lost": 0.0, "damaged": 0.0}
        counts = {"lost": 0, "damaged": 0}
        for row in rows:
            totals[row["problem_type"]] += float(row["cost"] or 0)
            counts[row["problem_type"]] += 1

        return {
            "data": [
                {
                    "id": str(row["id"]),
                    "shipment_id": str(row["shipment_id"]),
                    "order_number": row["order_number"],
                    "customer_name": row["customer_name"],
                    "problem_type": row["problem_type"],
                    "description": row["description"],
                    "vendor_name": row["vendor_name"],
                    "cost": float(row["cost"] or 0),
                    "reported_at": _iso(row["reported_at"]),
                }
                for row in rows
            ],
            "summary": {
                "counts": counts,
                "total_cost": totals,
                "grand_total": totals["lost"] + totals["damaged"],
            },
        }, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the lost-damaged report")
        return {"error": "Unable to build the lost-damaged report"}, 500


@app.get("/api/orders")
@login_required
def list_orders():
    """List the caller's organization's orders with their lines.

    This is a narrow enabler for the shipment create form, which needs to
    pick an order and the lines it may ship. Order entry — creating orders,
    reservations, totals and status changes — is C3's, and is not here.
    """
    try:
        rows = db.query(
            """
            select o.id, o.order_number, o.status,
                   c.id as customer_id, c.name as customer_name
            from orders o
            join customers c on c.id = o.customer_id
            where o.org_id = %s
            order by o.order_number desc
            """,
            (g.user["org_id"],),
        )
        items = db.query(
            """
            select oi.id, oi.order_id, oi.quantity, oi.unit_price,
                   i.id as inventory_item_id, i.name as item_name,
                   i.sku
            from order_items oi
            join orders o on o.id = oi.order_id
            join inventory_items i on i.id = oi.inventory_item_id
            where o.org_id = %s
            """,
            (g.user["org_id"],),
        )

        by_order = {}
        for item in items:
            by_order.setdefault(str(item["order_id"]), []).append(item)

        data = []
        for row in rows:
            data.append(
                {
                    "id": str(row["id"]),
                    "order_number": row["order_number"],
                    "status": row["status"],
                    "customer_id": str(row["customer_id"]),
                    "customer_name": row["customer_name"],
                    "items": [
                        {
                            "id": str(item["id"]),
                            "inventory_item_id": str(item["inventory_item_id"]),
                            "name": item["item_name"],
                            "sku": item["sku"],
                            "quantity": item["quantity"],
                            "unit_price": float(item["unit_price"]),
                        }
                        for item in by_order.get(str(row["id"]), [])
                    ],
                }
            )

        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list orders")
        return {"error": "Unable to list orders"}, 500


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
