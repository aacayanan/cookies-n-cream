import csv
import io
import os
import re
import secrets
import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from functools import wraps

import psycopg
from dotenv import load_dotenv
from flask import Flask, Response, g, request
from flask_cors import CORS
from psycopg import errors as pg_errors
from werkzeug.exceptions import BadRequest

import auth_store
import dashboard_logic
import db
import order_logic
import shipment_logic
import ticket_routes
import ticket_store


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


@app.get("/api/dashboard")
@login_required
def get_dashboard():
    """The caller's organization's dashboard: counts and recent activity.

    One lean query per domain keeps the landing page fast (NB-002, NB-005):
    counts and the recent lists are computed from the same rows by
    ``dashboard_logic.summarize``. Every query is scoped to the caller's
    organization; inventory is the shared supplier catalogue. ``?range=``
    selects the trend chart window (7d, 30d or 90d).
    """
    org = g.user["org_id"]
    raw_range = request.args.get("range", "30d").strip()
    trend_days = dashboard_logic.TREND_RANGES.get(raw_range)
    if trend_days is None:
        return {"error": "range must be one of 7d, 30d, 90d"}, 400
    try:
        # Newest first; amount_paid drives the overdue-invoice count.
        orders = db.query(
            """
            select o.id, o.order_number, o.status, o.total_amount, o.created_at,
                   o.expected_ship_date,
                   c.name as customer_name,
                   coalesce(
                     (select sum(oi.quantity) from order_items oi
                       where oi.order_id = o.id),
                     0
                   ) as item_quantity,
                   coalesce(
                     (select sum(p.amount) from order_payments p
                       where p.order_id = o.id),
                     0
                   ) as amount_paid
            from orders o
            join customers c on c.id = o.customer_id
            where o.org_id = %s
            order by o.created_at desc, o.order_number desc
            """,
            (org,),
        )
        shipments = db.query(
            """
            select s.id, s.tracking_number, s.carrier, s.status,
                   s.estimated_delivery_date, s.delivered_at, s.created_at
            from shipments s
            where s.org_id = %s
            order by s.created_at desc
            """,
            (org,),
        )
        inventory = db.query(
            """
            select i.id, i.sku, i.name, i.quantity_available, i.reorder_level
            from inventory_items i
            where i.is_active
            order by i.sku
            """
        )
        tickets = db.query(
            """
            select t.id, t.ticket_number, t.title, t.priority, t.status,
                   t.reported_on
            from trouble_tickets t
            where t.org_id = %s and t.status in ('open', 'in_progress')
            order by t.reported_on desc, t.ticket_number desc
            """,
            (org,),
        )

        # Payments from the start of the chart's previous window onward, so
        # the period-over-period change is computed from real dates. Revenue
        # is money received, not the billed order totals.
        window_start = date.today() - timedelta(days=2 * trend_days - 1)
        payments = db.query(
            """
            select p.received_on, p.amount
            from order_payments p
            join orders o on o.id = p.order_id
            where o.org_id = %s and p.received_on >= %s
            """,
            (org, window_start),
        )

        terms_days = int(
            get_validation_settings(org)["invoice.terms_days"]
        )
        data = dashboard_logic.summarize(
            orders,
            shipments,
            inventory,
            tickets,
            terms_days=terms_days,
            today=date.today(),
            payments=payments,
            trend_days=trend_days,
        )
        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the dashboard")
        return {"error": "Unable to load the dashboard"}, 500


@app.get("/api/flavors")
@login_required
def get_flavors():
    """The active global flavor catalogue, used by the inventory cards.

    Name, description and the image filename live in the database, so the
    cards stay data-driven. ``image_key`` refers to a file bundled under
    ``frontend/src/assets/inventory-pictures/``; the frontend renders a
    placeholder when the key is missing or unknown.
    """
    try:
        rows = db.query(
            """
            select id, name, description, image_key, sort_order
            from product_flavors
            where is_active
            order by sort_order, name
            """
        )
        return {"data": rows}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to retrieve flavors")
        return {"error": "Unable to retrieve flavors"}, 500


@app.get("/api/inventory")
@login_required
def get_inventory():
    try:
        # unit_price is cast to float8 so psycopg returns a float rather than
        # a Decimal, which Flask's JSON encoder cannot serialize.
        rows = db.query(
            """
            select i.id, i.flavor_id, i.sku, i.name, i.description, i.category,
                   i.quantity_on_hand, i.quantity_committed,
                   i.quantity_available, i.reorder_level,
                   i.unit_price::float8 as unit_price, i.is_active,
                   i.created_at, i.updated_at,
                   f.name as flavor_name, f.sort_order as flavor_sort_order,
                   cs.name as container_size_name,
                   cs.sort_order as container_size_sort_order
            from inventory_items i
            left join product_flavors f on f.id = i.flavor_id
            left join container_sizes cs on cs.id = i.container_size_id
            where i.is_active
            order by i.sku
            """
        )
        return {"data": rows}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to retrieve inventory")
        return {"error": "Unable to retrieve inventory"}, 500


@app.post("/api/inventory/<item_id>/removals")
@login_required
@require_role("admin")
def record_inventory_removal(item_id):
    """Record a defect or spoilage removal and return the ledger-linked ticket."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return {"error": "A removal reason and quantity are required"}, 400
    quantity = data.get("quantity")
    disposition = data.get("disposition")
    if type(quantity) is not int or not 0 < quantity <= 2147483647:
        return {"error": "Enter a positive whole-number quantity"}, 400
    if disposition not in ("defective", "spoilage"):
        return {"error": "Choose Defective product or Product spoilage"}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                """
                select id from public.apply_inventory_movement(
                    %s, 'adjustment', %s, %s, %s, null, null, %s
                )
                """,
                (item_id, -quantity, disposition, g.user["id"], _text(data.get("notes")) or None),
            )
            movement = cur.fetchone()
            cur.execute(
                """
                select id, ticket_number from trouble_tickets
                where inventory_movement_id = %s and org_id = %s
                """,
                (movement["id"], g.user["org_id"]),
            )
            ticket = cur.fetchone()
        return {
            "data": {
                "movement_id": str(movement["id"]),
                "ticket_id": str(ticket["id"]),
                "ticket_number": ticket["ticket_number"],
            },
        }, 201
    except (pg_errors.InvalidTextRepresentation, pg_errors.NoDataFound):
        return {"error": "Inventory item not found"}, 404
    except pg_errors.CheckViolation:
        return {"error": "Removal would leave insufficient stock for current reservations"}, 409
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except psycopg.Error:
        app.logger.exception("Unable to record the inventory removal")
        return {"error": "Unable to record the inventory removal"}, 502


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

            # C3 owns reservation consumption: consume committed stock for
            # exactly the quantity in shipment_box_items. A partial shipment
            # leaves the unshipped balance reserved (C4 handoff, issue #34).
            shipped_items = [
                {"order_item_id": item["order_item_id"], "quantity": item["quantity"]}
                for box in payload["boxes"]
                for item in box["items"]
            ]
            _consume_reservations_for_shipment(
                cur, order["id"], shipped_items, g.user["id"]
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
    except pg_errors.CheckViolation:
        return {"error": "Not enough stock on hand to ship that quantity"}, 409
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
    """Record a lost or damaged box and its trouble ticket together (SHP-008/009)."""
    payload, error = shipment_logic.validate_loss_damage_payload(
        request.get_json(silent=True) or {}
    )
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                """
                select s.id, s.order_id, o.order_number, o.customer_id
                from shipments s
                join orders o on o.id = s.order_id and o.org_id = s.org_id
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
                select %s, %s, %s::public.shipment_loss_damage_type, %s, %s, %s, %s
                where %s::uuid is null or exists (
                    select 1 from shipment_boxes where id = %s and shipment_id = %s
                )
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
                    payload["shipment_box_id"],
                    payload["shipment_box_id"],
                    shipment_id,
                ),
            )
            loss = cur.fetchone()
            if loss is None:
                return {"error": "Shipment box not found on this shipment"}, 404

            issue_type = f"{payload['problem_type'].capitalize()} shipment box"
            reported_on = ticket_store.utc_date(loss["reported_at"])
            ticket = ticket_store.insert_ticket(
                cur,
                g.user,
                title=f"{issue_type} on order {shipment['order_number']}",
                description=f"{payload['description']} (vendor: {vendor['name']})",
                problem_type=issue_type,
                customer_id=shipment.get("customer_id"),
                reported_on=reported_on,
                detected_on=reported_on,
                source_module="shipment_tracking",
                order_id=shipment["order_id"],
                shipment_id=shipment_id,
            )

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


# --- Orders (C3, REQ-006/UC-05, ORD-001/003/005/006/008-012/015) -------------
# An order is an `orders` row plus its `order_items`, the stock reservations
# they hold (`inventory_reservations` + `inventory_items.quantity_committed`),
# and the payments recorded against it (`order_payments`). Totals are always
# server-computed — a client-supplied price, total or shipping cost is ignored.
#
# Reservation consumption when stock ships belongs to C3 but runs inside C4's
# POST /api/shipments transaction (see `_consume_reservations_for_shipment`).

_ORDER_COLUMNS = """
    o.id, o.order_number, o.status, o.customer_id, o.notes,
    o.requested_shipping_type, o.requested_receipt_date, o.expected_ship_date,
    o.subtotal_amount, o.shipping_cost, o.billed_shipping_amount,
    o.shipping_adjustment_amount, o.total_amount, o.payment_received_at
"""

_ORDER_ITEM_COLUMNS = """
    oi.id, oi.order_id, oi.inventory_item_id, oi.quantity, oi.unit_price
"""

_INVENTORY_LOOKUP_SQL = """
    select i.id, i.name, i.sku, i.unit_price, i.quantity_on_hand,
           i.quantity_committed, i.quantity_available,
           f.name as flavor_name, cs.name as container_size_name
    from inventory_items i
    left join product_flavors f on f.id = i.flavor_id
    left join container_sizes cs on cs.id = i.container_size_id
"""


class _OrderRuleError(Exception):
    """A business-rule failure raised inside a transaction to force a rollback."""

    def __init__(self, status_code, payload):
        super().__init__(payload.get("error", "Order rule failed"))
        self.status_code = status_code
        self.payload = payload


def _group_rows(rows, key):
    grouped = {}
    for row in rows:
        grouped.setdefault(str(row[key]), []).append(row)
    return grouped


def _parse_optional_date(value, field):
    """Return (date, None) or (None, error message). Blank is None."""
    text = _text(value)
    if not text:
        return None, None
    try:
        return datetime.fromisoformat(text[:10]).date(), None
    except ValueError:
        return None, f"{field} must be a YYYY-MM-DD date"


def _validate_order_lines(raw_lines):
    """Return (lines, None) or (None, error). Prices are not accepted here."""
    if not isinstance(raw_lines, list) or not raw_lines:
        return None, "Add at least one order line"

    lines = []
    seen = set()
    for raw in raw_lines:
        if not isinstance(raw, dict):
            return None, "Each order line must be an object"
        item_id = _text(raw.get("inventory_item_id"))
        if not item_id:
            return None, "Each order line needs an inventory item"
        try:
            quantity = int(raw.get("quantity"))
        except (TypeError, ValueError):
            return None, "Each order line needs a positive quantity"
        if quantity <= 0:
            return None, "Each order line needs a positive quantity"
        if item_id in seen:
            return None, "An inventory item may appear only once per order"
        seen.add(item_id)
        lines.append({"inventory_item_id": item_id, "quantity": quantity})
    return lines, None


def _validate_order_payload(request_data, require_lines=True):
    """Validate an order body; a client-supplied price/total is ignored."""
    if not isinstance(request_data, dict):
        return None, "An order requires a customer and at least one line"

    customer_id = _text(request_data.get("customer_id"))
    if require_lines and not customer_id:
        return None, "A customer is required"

    lines = None
    if request_data.get("lines") is not None:
        lines, error = _validate_order_lines(request_data.get("lines"))
        if error:
            return None, error
    elif require_lines:
        return None, "Add at least one order line"

    dates = {}
    for field in ("requested_receipt_date", "expected_ship_date"):
        parsed, error = _parse_optional_date(request_data.get(field), field)
        if error:
            return None, error
        dates[field] = parsed

    return {
        "customer_id": customer_id,
        "lines": lines,
        "notes": _text(request_data.get("notes")) or None,
        "requested_shipping_type": _text(
            request_data.get("requested_shipping_type")
        )
        or None,
        **dates,
    }, None


def _price_lines(lines, inventory_by_id):
    """Attach the server-side inventory price to each requested line."""
    return [
        {
            "inventory_item_id": line["inventory_item_id"],
            "quantity": line["quantity"],
            "unit_price": inventory_by_id[line["inventory_item_id"]]["unit_price"],
        }
        for line in lines
    ]


def _expected_dates_for(cur, item_ids):
    """min(planned_receipts.expected_date) per item — the ORD-009 ETA."""
    if not item_ids:
        return {}
    cur.execute(
        """
        select inventory_item_id, min(expected_date) as expected_date
        from planned_receipts
        where inventory_item_id = any(%s::uuid[]) and status = 'planned'
        group by inventory_item_id
        """,
        (item_ids,),
    )
    return {
        str(row["inventory_item_id"]): row["expected_date"]
        for row in cur.fetchall()
    }


def _reserve_lines(cur, order_id, priced_lines, expected_dates):
    """Reserve each line atomically; return the shortages (never partial).

    The conditional UPDATE re-evaluates `quantity_on_hand - quantity_committed
    >= :n` after taking the row lock, so two concurrent reservations cannot
    both consume the same available stock.
    """
    shortages = []
    for line in priced_lines:
        item_id = line["inventory_item_id"]
        quantity = int(line["quantity"])
        cur.execute(
            """
            update inventory_items
               set quantity_committed = quantity_committed + %s
             where id = %s
               and quantity_on_hand - quantity_committed >= %s
            returning quantity_available
            """,
            (quantity, item_id, quantity),
        )
        reserved = cur.fetchone()
        if reserved is None:
            cur.execute(
                "select quantity_available from inventory_items where id = %s",
                (item_id,),
            )
            available = cur.fetchone() or {"quantity_available": 0}
            shortages.append(
                {
                    "inventory_item_id": item_id,
                    "requested_quantity": quantity,
                    "available_quantity": int(
                        available.get("quantity_available", 0)
                    ),
                    "expected_date": _iso(expected_dates.get(item_id)),
                }
            )
            continue

        cur.execute(
            """
            insert into order_items
                (order_id, inventory_item_id, quantity, unit_price)
            values (%s, %s, %s, %s)
            returning id
            """,
            (order_id, item_id, quantity, line["unit_price"]),
        )
        order_item = cur.fetchone()
        cur.execute(
            """
            insert into inventory_reservations
                (order_id, order_item_id, inventory_item_id, quantity)
            values (%s, %s, %s, %s)
            """,
            (order_id, order_item["id"], item_id, quantity),
        )

    return shortages


def _release_reservations(cur, order_id):
    """Release every active reservation and return its remaining stock."""
    cur.execute(
        """
        select id, inventory_item_id, quantity, consumed_quantity
        from inventory_reservations
        where order_id = %s and status = 'active'
        """,
        (order_id,),
    )
    for reservation in cur.fetchall():
        remaining = int(reservation["quantity"]) - int(
            reservation.get("consumed_quantity", 0) or 0
        )
        if remaining > 0:
            cur.execute(
                """
                update inventory_items
                   set quantity_committed = quantity_committed - %s
                 where id = %s
                """,
                (remaining, reservation["inventory_item_id"]),
            )
        cur.execute(
            """
            update inventory_reservations
               set status = 'released', released_at = now()
             where id = %s
            """,
            (reservation["id"],),
        )


def _consume_reservations_for_shipment(cur, order_id, new_box_items, actor_id):
    """Consume reservations and record the stock movement when goods ship.

    A partial shipment consumes only what it carries; the unshipped balance
    stays committed. An order created before C3 — or by the C4 demo seed — has
    no reservation row, so there is nothing to consume, but the physical stock
    still leaves; the shipment movement is written either way.
    """
    if not new_box_items:
        return

    shipped_by_item = {}
    for row in new_box_items:
        key = str(row["order_item_id"])
        shipped_by_item[key] = shipped_by_item.get(key, 0) + int(row["quantity"])

    cur.execute(
        """
        select oi.id, oi.inventory_item_id,
               coalesce(
                 (select ir.quantity - ir.consumed_quantity
                    from inventory_reservations ir
                   where ir.order_item_id = oi.id and ir.status = 'active'),
                 0
               ) as reservation_remaining
        from order_items oi
        where oi.order_id = %s and oi.id = any(%s::uuid[])
        """,
        (order_id, sorted(shipped_by_item)),
    )
    order_items_by_id = {str(row["id"]): row for row in cur.fetchall()}
    if not order_items_by_id:
        return

    shipped_by_inventory = {}
    consume_by_order_item = {}
    for order_item_id, shipped in shipped_by_item.items():
        order_item = order_items_by_id.get(order_item_id)
        if order_item is None or not order_item.get("inventory_item_id"):
            continue
        inventory_item_id = str(order_item["inventory_item_id"])
        shipped_by_inventory[inventory_item_id] = (
            shipped_by_inventory.get(inventory_item_id, 0) + shipped
        )
        remaining = int(order_item.get("reservation_remaining", 0) or 0)
        consume = min(shipped, remaining)
        if consume > 0:
            consume_by_order_item[order_item_id] = consume

    # Consume the reservation before reducing on-hand, so the
    # `quantity_committed <= quantity_on_hand` check holds throughout.
    for order_item_id, consume in consume_by_order_item.items():
        inventory_item_id = str(
            order_items_by_id[order_item_id]["inventory_item_id"]
        )
        cur.execute(
            """
            update inventory_items
               set quantity_committed = greatest(quantity_committed - %s, 0)
             where id = %s
            """,
            (consume, inventory_item_id),
        )
        cur.execute(
            """
            update inventory_reservations
               set consumed_quantity = least(consumed_quantity + %s, quantity),
                   status = case
                              when consumed_quantity + %s >= quantity
                                   then 'consumed'::public.reservation_status
                              else status
                            end
             where order_item_id = %s and status = 'active'
            """,
            (consume, consume, order_item_id),
        )

    # Physical stock leaves through the sanctioned ledger function (INV-006/
    # 007): it locks the row, refuses to take stock below zero and writes the
    # actor/time/order history.
    for inventory_item_id, shipped in shipped_by_inventory.items():
        if shipped <= 0:
            continue
        cur.execute(
            """
            select public.apply_inventory_movement(
              %s, 'shipment'::public.inventory_movement_type, %s,
              'shipped'::public.inventory_disposition, %s, %s, null, %s
            )
            """,
            (inventory_item_id, -shipped, actor_id, order_id, "Shipment created"),
        )


@app.get("/api/orders")
@login_required
def list_orders():
    """List the caller's organization's orders with lines, totals and state.

    Keeps the C4 shipment form's `items[]` shape and adds the C3 fields.
    """
    try:
        org = g.user["org_id"]
        orders = db.query(
            f"""
            select {_ORDER_COLUMNS}
            from orders o
            where o.org_id = %s
            order by o.order_number desc
            """,
            (org,),
        )
        if not orders:
            return {"data": []}, 200

        order_ids = [str(row["id"]) for row in orders]
        items = db.query(
            f"""
            select {_ORDER_ITEM_COLUMNS}
            from order_items oi
            join orders o on o.id = oi.order_id
            where o.org_id = %s
            """,
            (org,),
        )
        shipments = db.query(
            """
            select s.id, s.order_id, s.status, s.shipping_cost,
                   s.destination_address_line_1, s.destination_city,
                   s.destination_state, s.destination_postal_code
            from shipments s
            join orders o on o.id = s.order_id
            where o.org_id = %s
            """,
            (org,),
        )
        box_items = db.query(
            """
            select sbi.order_item_id, sbi.quantity, s.order_id
            from shipment_box_items sbi
            join shipment_boxes sb on sb.id = sbi.shipment_box_id
            join shipments s on s.id = sb.shipment_id
            where s.org_id = %s
            """,
            (org,),
        )
        payments = db.query(
            """
            select order_id, received_on
            from order_payments
            where order_id = any(%s::uuid[])
            """,
            (order_ids,),
        )
        customers = db.query(
            """
            select c.id, c.name, c.status
            from customers c
            where c.org_id = %s
            """,
            (org,),
        )
        inventory = db.query(_INVENTORY_LOOKUP_SQL)

        data = order_logic.build_orders_response_for_shipments(
            orders,
            {str(row["id"]): row for row in customers},
            _group_rows(items, "order_id"),
            {str(row["id"]): row for row in inventory},
            _group_rows(shipments, "order_id"),
            _group_rows(box_items, "order_id"),
            _group_rows(payments, "order_id"),
        )
        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to list orders")
        return {"error": "Unable to list orders"}, 500


@app.get("/api/orders/<order_id>")
@login_required
def get_order(order_id):
    """One order with lines, addresses, shipments, payments and fulfillment."""
    try:
        org = g.user["org_id"]
        rows = db.query(
            f"""
            select {_ORDER_COLUMNS}
            from orders o
            where o.id = %s and o.org_id = %s
            """,
            (order_id, org),
        )
        if not rows:
            return {"error": "Order not found"}, 404
        order = rows[0]

        items = db.query(
            f"""
            select {_ORDER_ITEM_COLUMNS}
            from order_items oi
            where oi.order_id = %s
            """,
            (order_id,),
        )
        shipments = db.query(
            """
            select s.id, s.order_id, s.status, s.shipping_cost,
                   s.destination_address_line_1, s.destination_city,
                   s.destination_state, s.destination_postal_code
            from shipments s
            where s.order_id = %s
            """,
            (order_id,),
        )
        box_items = db.query(
            """
            select sbi.order_item_id, sbi.quantity, s.order_id
            from shipment_box_items sbi
            join shipment_boxes sb on sb.id = sbi.shipment_box_id
            join shipments s on s.id = sb.shipment_id
            where s.order_id = %s
            """,
            (order_id,),
        )
        payments = db.query(
            """
            select order_id, amount, received_on
            from order_payments
            where order_id = %s
            order by received_on
            """,
            (order_id,),
        )
        customers = db.query(
            """
            select c.id, c.name, c.status
            from customers c
            where c.id = %s and c.org_id = %s
            """,
            (order["customer_id"], org),
        )
        item_ids = [str(row["inventory_item_id"]) for row in items]
        inventory = (
            db.query(
                f"{_INVENTORY_LOOKUP_SQL} where i.id = any(%s::uuid[])",
                (item_ids,),
            )
            if item_ids
            else []
        )

        [built] = order_logic.build_orders_response_for_shipments(
            [order],
            {str(row["id"]): row for row in customers},
            {str(order["id"]): items},
            {str(row["id"]): row for row in inventory},
            {str(order["id"]): shipments},
            {str(order["id"]): box_items},
            {str(order["id"]): payments},
        )

        addresses = _load_addresses([order["customer_id"]])
        by_kind = addresses.get(str(order["customer_id"]), {})
        built["notes"] = order.get("notes")
        built["shipping_address"] = _serialize_address(by_kind.get("shipping"))
        built["billing_address"] = _serialize_address(by_kind.get("billing"))
        built["payments"] = [
            {
                "amount": float(payment["amount"]),
                "received_on": _iso(payment["received_on"]),
            }
            for payment in payments
        ]
        return {"data": built}, 200

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Order not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to retrieve order")
        return {"error": "Unable to retrieve order"}, 500


@app.post("/api/orders")
@login_required
def create_order():
    """Create an order, reserve its stock and compute its totals (ORD-006/010).

    The customer must exist and have a complete shipping address (GEN-028).
    The subtotal is the server-side inventory price times the requested
    quantity; the client cannot set a line cost, total or shipping cost.
    """
    payload, error = _validate_order_payload(request.get_json(silent=True) or {})
    if error:
        return {"error": error}, 400

    try:
        # GEN-011: the org's order limits (admins can change them).
        limits = org_order_limits(g.user["org_id"])
        with db.transaction() as cur:
            cur.execute(
                """
                select c.id, c.name, c.status
                from customers c
                where c.id = %s and c.org_id = %s
                """,
                (payload["customer_id"], g.user["org_id"]),
            )
            customer = cur.fetchone()
            if customer is None:
                raise _OrderRuleError(404, {"error": "Customer not found"})

            cur.execute(
                """
                select address_line_1
                from customer_addresses
                where customer_id = %s and kind = 'shipping'
                """,
                (customer["id"],),
            )
            address = cur.fetchone()
            if address is None or not _text(address.get("address_line_1")):
                raise _OrderRuleError(
                    400,
                    {
                        "error": (
                            "Add a complete shipping address before taking "
                            "an order"
                        )
                    },
                )

            item_ids = [line["inventory_item_id"] for line in payload["lines"]]
            cur.execute(
                f"{_INVENTORY_LOOKUP_SQL} where i.id = any(%s::uuid[])",
                (item_ids,),
            )
            inventory_by_id = {
                str(row["id"]): row for row in cur.fetchall()
            }
            if any(item_id not in inventory_by_id for item_id in item_ids):
                raise _OrderRuleError(
                    400,
                    {"error": "An order line names an unknown inventory item"},
                )

            priced = _price_lines(payload["lines"], inventory_by_id)
            subtotal = order_logic.compute_order_totals(priced)
            total = subtotal  # no shipping has been incurred at entry
            allowed, limit = order_logic.check_order_limit(
                customer["status"], total, limits
            )
            if not allowed:
                raise _OrderRuleError(
                    400,
                    {
                        "error": (
                            f"This {customer['status']} customer is limited "
                            f"to ${limit:.2f} per order; this order totals "
                            f"${total:.2f}"
                        ),
                        "limit": float(limit),
                        "total": float(total),
                    },
                )

            cur.execute(
                """
                insert into orders
                    (org_id, customer_id, status, notes,
                     requested_shipping_type, requested_receipt_date,
                     expected_ship_date, subtotal_amount, shipping_cost,
                     total_amount, created_by)
                values (%s, %s, 'processing'::public.order_status, %s, %s,
                        %s, %s, %s, 0, %s, %s)
                returning id, order_number
                """,
                (
                    g.user["org_id"],
                    customer["id"],
                    payload["notes"],
                    payload["requested_shipping_type"],
                    payload["requested_receipt_date"],
                    payload["expected_ship_date"],
                    subtotal,
                    total,
                    g.user["id"],
                ),
            )
            order = cur.fetchone()

            expected_dates = _expected_dates_for(cur, item_ids)
            shortages = _reserve_lines(cur, order["id"], priced, expected_dates)
            if shortages:
                raise _OrderRuleError(
                    409,
                    {"error": "Insufficient inventory", "shortage": shortages},
                )

        return {
            "message": "Order created",
            "data": {
                "id": str(order["id"]),
                "order_number": order.get("order_number"),
                "status": "processing",
                "subtotal_amount": str(subtotal),
                "shipping_cost": "0.00",
                "total_amount": str(total),
            },
        }, 201

    except _OrderRuleError as exc:
        return exc.payload, exc.status_code
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Customer not found"}, 404
    except pg_errors.CheckViolation:
        return {"error": "Inventory reservation failed"}, 409
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to create order")
        return {"error": "Unable to create order"}, 502


@app.patch("/api/orders/<order_id>")
@login_required
@require_role("admin")
def update_order(order_id):
    """Modify an order (GEN-029). Line changes are refused after shipment.

    A post-shipment modification still bills the shipping already incurred
    (ORD-014) — never a client-supplied cost.
    """
    payload, error = _validate_order_payload(
        request.get_json(silent=True) or {}, require_lines=False
    )
    if error:
        return {"error": error}, 400

    try:
        # GEN-011: the org's order limits (admins can change them).
        limits = org_order_limits(g.user["org_id"])
        with db.transaction() as cur:
            cur.execute(
                f"""
                select {_ORDER_COLUMNS}, c.status as customer_status
                from orders o
                join customers c on c.id = o.customer_id
                where o.id = %s and o.org_id = %s
                """,
                (order_id, g.user["org_id"]),
            )
            order = cur.fetchone()
            if order is None:
                raise _OrderRuleError(404, {"error": "Order not found"})
            if order["status"] == "cancelled":
                raise _OrderRuleError(
                    409, {"error": "A cancelled order cannot be modified"}
                )

            cur.execute(
                f"""
                select {_ORDER_ITEM_COLUMNS}
                from order_items oi
                where oi.order_id = %s
                """,
                (order_id,),
            )
            existing_items = cur.fetchall()
            cur.execute(
                """
                select s.id, s.status, s.shipping_cost
                from shipments s
                where s.order_id = %s
                """,
                (order_id,),
            )
            shipments = cur.fetchall()
            cur.execute(
                """
                select sbi.order_item_id, sbi.quantity
                from shipment_box_items sbi
                join shipment_boxes sb on sb.id = sbi.shipment_box_id
                join shipments s on s.id = sb.shipment_id
                where s.order_id = %s
                """,
                (order_id,),
            )
            box_items = cur.fetchall()
            shipped = sum(int(row["quantity"]) for row in box_items)

            subtotal = order_logic._money(order.get("subtotal_amount"))
            if payload["lines"] is not None:
                if shipped > 0:
                    raise _OrderRuleError(
                        409,
                        {
                            "error": (
                                "Order lines cannot change after part of the "
                                "order has shipped"
                            )
                        },
                    )

                item_ids = [
                    line["inventory_item_id"] for line in payload["lines"]
                ]
                cur.execute(
                    f"{_INVENTORY_LOOKUP_SQL} where i.id = any(%s::uuid[])",
                    (item_ids,),
                )
                inventory_by_id = {
                    str(row["id"]): row for row in cur.fetchall()
                }
                if any(item_id not in inventory_by_id for item_id in item_ids):
                    raise _OrderRuleError(
                        400,
                        {"error": "An order line names an unknown inventory item"},
                    )

                priced = _price_lines(payload["lines"], inventory_by_id)
                subtotal = order_logic.compute_order_totals(priced)
                allowed, limit = order_logic.check_order_limit(
                    order.get("customer_status", "ok"), subtotal, limits
                )
                if not allowed:
                    raise _OrderRuleError(
                        400,
                        {
                            "error": (
                                f"This customer is limited to ${limit:.2f} "
                                f"per order; this order totals ${subtotal:.2f}"
                            ),
                            "limit": float(limit),
                            "total": float(subtotal),
                        },
                    )

                _release_reservations(cur, order_id)
                cur.execute(
                    "delete from order_items where order_id = %s", (order_id,)
                )
                expected_dates = _expected_dates_for(cur, item_ids)
                shortages = _reserve_lines(
                    cur, order_id, priced, expected_dates
                )
                if shortages:
                    raise _OrderRuleError(
                        409,
                        {
                            "error": "Insufficient inventory",
                            "shortage": shortages,
                        },
                    )

            billing = order_logic.apply_ord_014_post_shipment_billing(
                {
                    "status": order["status"],
                    "subtotal_amount": str(subtotal),
                    "billed_shipping_amount": str(
                        order.get("billed_shipping_amount") or "0.00"
                    ),
                    "shipped_quantity": shipped,
                },
                shipments,
                action="modify",
            )

            cur.execute(
                """
                update orders
                   set notes = coalesce(%s, notes),
                       requested_shipping_type = coalesce(%s, requested_shipping_type),
                       requested_receipt_date = coalesce(%s, requested_receipt_date),
                       expected_ship_date = coalesce(%s, expected_ship_date),
                       subtotal_amount = %s,
                       shipping_cost = %s,
                       billed_shipping_amount = %s,
                       shipping_adjustment_amount = %s,
                       total_amount = %s
                 where id = %s and org_id = %s
                returning id
                """,
                (
                    payload["notes"],
                    payload["requested_shipping_type"],
                    payload["requested_receipt_date"],
                    payload["expected_ship_date"],
                    subtotal,
                    billing["shipping_cost"],
                    billing["billed_shipping_amount"],
                    billing["shipping_adjustment_amount"],
                    billing["total_amount"],
                    order_id,
                    g.user["org_id"],
                ),
            )
            if cur.fetchone() is None:
                raise _OrderRuleError(404, {"error": "Order not found"})

        return {
            "message": "Order updated",
            "data": {
                "id": str(order_id),
                "subtotal_amount": str(subtotal),
                "shipping_cost": billing["shipping_cost"],
                "total_amount": billing["total_amount"],
                "shipping_adjustment_amount": billing[
                    "shipping_adjustment_amount"
                ],
            },
        }, 200

    except _OrderRuleError as exc:
        return exc.payload, exc.status_code
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Order not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update order")
        return {"error": "Unable to update order"}, 502


@app.post("/api/orders/<order_id>/cancel")
@login_required
@require_role("admin")
def cancel_order(order_id):
    """Cancel an unfinished order and restore the previous state (GEN-031/032).

    An unshipped order releases its reservations and zeroes its totals. A
    partially shipped order releases the unshipped balance and bills the
    shipping already incurred (ORD-014).
    """
    try:
        with db.transaction() as cur:
            cur.execute(
                f"""
                select {_ORDER_COLUMNS}
                from orders o
                where o.id = %s and o.org_id = %s
                """,
                (order_id, g.user["org_id"]),
            )
            order = cur.fetchone()
            if order is None:
                raise _OrderRuleError(404, {"error": "Order not found"})
            if order["status"] == "cancelled":
                raise _OrderRuleError(
                    409, {"error": "Order is already cancelled"}
                )

            cur.execute(
                """
                select s.id, s.status, s.shipping_cost
                from shipments s
                where s.order_id = %s
                """,
                (order_id,),
            )
            shipments = cur.fetchall()
            cur.execute(
                """
                select sbi.order_item_id, sbi.quantity
                from shipment_box_items sbi
                join shipment_boxes sb on sb.id = sbi.shipment_box_id
                join shipments s on s.id = sb.shipment_id
                where s.order_id = %s
                """,
                (order_id,),
            )
            box_items = cur.fetchall()
            shipped = sum(int(row["quantity"]) for row in box_items)

            _release_reservations(cur, order_id)

            billing = order_logic.apply_ord_014_post_shipment_billing(
                {
                    "status": order["status"],
                    "subtotal_amount": str(
                        order.get("subtotal_amount") or "0.00"
                    ),
                    "billed_shipping_amount": str(
                        order.get("billed_shipping_amount") or "0.00"
                    ),
                    "shipped_quantity": shipped,
                },
                shipments,
                action="cancel",
            )

            cur.execute(
                """
                update orders
                   set status = 'cancelled'::public.order_status,
                       shipping_cost = %s,
                       billed_shipping_amount = %s,
                       shipping_adjustment_amount = %s,
                       total_amount = %s
                 where id = %s and org_id = %s
                returning id
                """,
                (
                    billing["shipping_cost"],
                    billing["billed_shipping_amount"],
                    billing["shipping_adjustment_amount"],
                    billing["total_amount"],
                    order_id,
                    g.user["org_id"],
                ),
            )
            if cur.fetchone() is None:
                raise _OrderRuleError(404, {"error": "Order not found"})

        return {
            "message": "Order cancelled",
            "data": {
                "id": str(order_id),
                "status": "cancelled",
                "shipping_cost": billing["shipping_cost"],
                "total_amount": billing["total_amount"],
            },
        }, 200

    except _OrderRuleError as exc:
        return exc.payload, exc.status_code
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Order not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to cancel order")
        return {"error": "Unable to cancel order"}, 502


@app.post("/api/orders/<order_id>/payments")
@login_required
@require_role("admin")
def record_order_payment(order_id):
    """Record a payment date and push it to the order's shipments (ORD-015)."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return {"error": "Enter a payment date"}, 400

    received_on, error = _parse_optional_date(data.get("received_on"), "received_on")
    if error:
        return {"error": error}, 400
    if received_on is None:
        return {"error": "A payment date is required"}, 400

    try:
        amount = float(data.get("amount") or 0)
    except (TypeError, ValueError):
        return {"error": "Payment amount must be a number"}, 400
    if amount < 0:
        return {"error": "Payment amount cannot be negative"}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                "select id from orders where id = %s and org_id = %s",
                (order_id, g.user["org_id"]),
            )
            if cur.fetchone() is None:
                raise _OrderRuleError(404, {"error": "Order not found"})

            cur.execute(
                """
                insert into order_payments
                    (order_id, amount, received_on, notes, recorded_by)
                values (%s, %s, %s, %s, %s)
                returning id
                """,
                (
                    order_id,
                    amount,
                    received_on,
                    _text(data.get("notes")) or None,
                    g.user["id"],
                ),
            )
            payment = cur.fetchone()

            cur.execute(
                """
                select max(received_on) as latest
                from order_payments
                where order_id = %s
                """,
                (order_id,),
            )
            latest = (cur.fetchone() or {}).get("latest") or received_on

            cur.execute(
                """
                update orders
                   set payment_received_at = %s::timestamptz
                 where id = %s and org_id = %s
                """,
                (latest, order_id, g.user["org_id"]),
            )
            cur.execute(
                """
                update shipments
                   set payment_received_at = %s::timestamptz
                 where order_id = %s
                """,
                (latest, order_id),
            )

        return {
            "message": "Payment recorded",
            "data": {
                "id": str(payment["id"]),
                "received_on": _iso(received_on),
                "amount": amount,
            },
        }, 201

    except _OrderRuleError as exc:
        return exc.payload, exc.status_code
    except pg_errors.InvalidTextRepresentation:
        return {"error": "Order not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to record payment")
        return {"error": "Unable to record payment"}, 502


@app.post("/api/orders/availability")
@login_required
def order_availability():
    """Check stock for proposed lines without reserving it (ORD-008/009)."""
    data = request.get_json(silent=True) or {}
    lines, error = _validate_order_lines(
        data.get("lines") if isinstance(data, dict) else None
    )
    if error:
        return {"error": error}, 400

    try:
        item_ids = [line["inventory_item_id"] for line in lines]
        inventory = db.query(
            """
            select id, quantity_on_hand, quantity_committed, quantity_available
            from inventory_items
            where id = any(%s::uuid[])
            """,
            (item_ids,),
        )
        inventory_by_id = {str(row["id"]): row for row in inventory}

        receipts = db.query(
            """
            select inventory_item_id, min(expected_date) as expected_date
            from planned_receipts
            where inventory_item_id = any(%s::uuid[]) and status = 'planned'
            group by inventory_item_id
            """,
            (item_ids,),
        )
        expected_dates = {
            str(row["inventory_item_id"]): row["expected_date"]
            for row in receipts
        }

        data = []
        for line in lines:
            item_id = line["inventory_item_id"]
            inv = inventory_by_id.get(item_id, {})
            on_hand = int(inv.get("quantity_on_hand", 0))
            committed = int(inv.get("quantity_committed", 0))
            available = int(inv.get("quantity_available", on_hand - committed))
            requested = int(line["quantity"])
            data.append(
                {
                    "inventory_item_id": item_id,
                    "requested_quantity": requested,
                    "available_quantity": available,
                    "sufficient": requested <= available,
                    "expected_date": _iso(expected_dates.get(item_id)),
                }
            )
        return {"data": data}, 200

    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to check inventory availability")
        return {"error": "Unable to check inventory availability"}, 500


@app.post("/api/orders/shortage-ticket")
@login_required
def request_shortage_ticket():
    """Record a user-requested report of an order that could not be taken (ORD-011)."""
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return {"error": "A customer and at least one line are required"}, 400

    customer_id = _text(data.get("customer_id"))
    if not customer_id:
        return {"error": "A customer is required"}, 400
    lines, error = _validate_order_lines(data.get("lines"))
    if error:
        return {"error": error}, 400

    try:
        with db.transaction() as cur:
            cur.execute(
                """
                select c.id from customers c
                where c.id = %s and c.org_id = %s for key share
                """,
                (customer_id, g.user["org_id"]),
            )
            if cur.fetchone() is None:
                return {"error": "Customer not found"}, 404
            cur.execute(
                """
                select id, name, quantity_available from inventory_items
                where id = any(%s::uuid[])
                """,
                ([line["inventory_item_id"] for line in lines],),
            )
            inventory = {str(item["id"]): item for item in cur.fetchall()}
            if any(line["inventory_item_id"] not in inventory for line in lines):
                return {"error": "Inventory item not found"}, 404
            details = []
            for line in lines:
                item = inventory[line["inventory_item_id"]]
                if line["quantity"] > item["quantity_available"]:
                    details.append(
                        f"{item['name']}: {line['quantity']} requested, {item['quantity_available']} available"
                    )
            if not details:
                return {"error": "Inventory can now fulfill the requested quantities"}, 409
            notes = _text(data.get("description"))
            description = "Order could not be taken because inventory is insufficient. " + "; ".join(details)
            if notes:
                description += "\n" + notes
            detected_on = datetime.now(timezone.utc).date()
            ticket = ticket_store.insert_ticket(
                cur,
                g.user,
                title="Shortage on a new order",
                description=description,
                priority="high",
                problem_type="Inventory shortage",
                customer_id=customer_id,
                reported_on=detected_on,
                detected_on=detected_on,
                source_module="order_entry",
                shortage_lines=lines,
            )

        return {
            "message": "Trouble ticket created",
            "data": {
                "id": str(ticket["id"]),
                "ticket_number": ticket.get("ticket_number"),
            },
        }, 201

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Customer not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to create the shortage ticket")
        return {"error": "Unable to create the shortage ticket"}, 502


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


# --- Validation settings (C6, GEN-011) ----------------------------------------
# Business-rule parameters an organization's admins can change without a code
# change. The defaults live here; validation_settings stores only the values
# an org changed. Everyone reads; only admins write (enforced here).

VALIDATION_SETTINGS = {
    "order_limit.ok": {
        "label": "Order limit: OK customers",
        "description": "Largest order total, in dollars, for a customer with OK status (ORD-012).",
        "default": Decimal("3000.00"),
        "min": Decimal("0"),
        "max": Decimal("1000000"),
        "integer": False,
        "unit": "dollars",
    },
    "order_limit.shaky": {
        "label": "Order limit: Shaky customers",
        "description": "Largest order total, in dollars, for a customer with Shaky status (ORD-012).",
        "default": Decimal("500.00"),
        "min": Decimal("0"),
        "max": Decimal("1000000"),
        "integer": False,
        "unit": "dollars",
    },
    "invoice.terms_days": {
        "label": "Invoice payment terms",
        "description": "Days after the order date that payment is due; drives due dates and days overdue (ORD-016).",
        "default": Decimal("30"),
        "min": Decimal("0"),
        "max": Decimal("365"),
        "integer": True,
        "unit": "days",
    },
}


def get_validation_settings(org_id):
    """{key: Decimal} for every setting, the org's value or the default."""
    values = {key: spec["default"] for key, spec in VALIDATION_SETTINGS.items()}
    rows = db.query(
        "select setting_key, value from validation_settings where org_id = %s",
        (org_id,),
    )
    for row in rows:
        if row["setting_key"] in values:
            values[row["setting_key"]] = Decimal(str(row["value"]))
    return values


def org_order_limits(org_id):
    """The org's per-status order limits, in order_logic.ORDER_LIMITS shape."""
    values = get_validation_settings(org_id)
    return {
        "ok": values["order_limit.ok"],
        "shaky": values["order_limit.shaky"],
        "preferred": None,  # preferred customers are unlimited (ORD-012)
    }


def _serialize_setting(key, value):
    spec = VALIDATION_SETTINGS[key]
    as_number = int if spec["integer"] else float
    return {
        "key": key,
        "label": spec["label"],
        "description": spec["description"],
        "unit": spec["unit"],
        "integer": spec["integer"],
        "min": as_number(spec["min"]),
        "max": as_number(spec["max"]),
        "default": as_number(spec["default"]),
        "value": as_number(value),
        "customized": value != spec["default"],
    }


def _parse_setting_value(key, raw):
    """(Decimal, None) or (None, error message) for a PUT body value."""
    spec = VALIDATION_SETTINGS[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        return None, "value must be a number"
    try:
        value = Decimal(str(raw).strip())
    except Exception:
        return None, "value must be a number"
    if not value.is_finite():
        return None, "value must be a number"
    if spec["integer"] and value != value.to_integral_value():
        return None, "value must be a whole number"
    if value < spec["min"] or value > spec["max"]:
        return None, f"value must be between {spec['min']} and {spec['max']}"
    if value.as_tuple().exponent < -2:
        return None, "value can have at most two decimal places"
    return value, None


@app.get("/api/settings/validation")
@login_required
def list_validation_settings():
    try:
        values = get_validation_settings(g.user["org_id"])
        return {
            "data": [_serialize_setting(key, values[key]) for key in VALIDATION_SETTINGS]
        }, 200
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to load validation settings")
        return {"error": "Unable to load validation settings"}, 500


@app.put("/api/settings/validation/<setting_key>")
@login_required
@require_role("admin")
def update_validation_setting(setting_key):
    if setting_key not in VALIDATION_SETTINGS:
        return {"error": "Unknown setting"}, 404
    payload = request.get_json(silent=True) or {}
    raw = payload.get("value") if isinstance(payload, dict) else None
    value, error = _parse_setting_value(setting_key, raw)
    if error:
        return {"error": error}, 400

    try:
        db.query(
            """
            insert into validation_settings (org_id, setting_key, value, updated_by)
            values (%s, %s, %s, %s)
            on conflict (org_id, setting_key) do update
               set value = excluded.value,
                   updated_by = excluded.updated_by
            """,
            (g.user["org_id"], setting_key, value, g.user["id"]),
        )
        return {
            "message": "Setting updated",
            "data": _serialize_setting(setting_key, value),
        }, 200
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to update validation setting")
        return {"error": "Unable to update validation setting"}, 502


@app.delete("/api/settings/validation/<setting_key>")
@login_required
@require_role("admin")
def reset_validation_setting(setting_key):
    if setting_key not in VALIDATION_SETTINGS:
        return {"error": "Unknown setting"}, 404
    try:
        db.query(
            "delete from validation_settings where org_id = %s and setting_key = %s",
            (g.user["org_id"], setting_key),
        )
        return "", 204
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to reset validation setting")
        return {"error": "Unable to reset validation setting"}, 502


# --- Outstanding invoices report (C6, ORD-016) ---------------------------------
# One row per order with a balance: total_amount minus the payments recorded in
# order_payments. Sorted by customer, then due date (ORD-016). The customer and
# as-of date filters give the "parts" view GEN-018 asks for.
#
# Interim rule, pending DEC-009 (invoice due dates are still undecided): the
# invoice date is the order date and payment is due a number of days later.
# The number of days is the org's "invoice.terms_days" validation setting
# (GEN-011, default 30); INVOICE_TERMS_DAYS is that default.

INVOICE_TERMS_DAYS = int(VALIDATION_SETTINGS["invoice.terms_days"]["default"])


def _parse_as_of(value):
    """The report date from ?as_of=YYYY-MM-DD; today when absent."""
    if not value:
        return date.today(), None
    try:
        return date.fromisoformat(value), None
    except ValueError:
        return None, "as_of must be a date in YYYY-MM-DD format"


def _as_date(value):
    """A date from a date, datetime, or ISO string (tests seed strings)."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def build_outstanding_invoice(row, as_of, terms_days=INVOICE_TERMS_DAYS):
    """Turn one query row into a report line; pure, so it is unit-tested."""
    total = Decimal(str(row["total_amount"]))
    paid = Decimal(str(row["amount_paid"]))
    invoice_date = _as_date(row["invoice_date"])
    due_date = invoice_date + timedelta(days=terms_days)
    return {
        "order_id": str(row["order_id"]),
        "order_number": row["order_number"],
        "customer_id": str(row["customer_id"]),
        "customer_name": row["customer_name"],
        "status": row["status"],
        "invoice_date": invoice_date.isoformat(),
        "due_date": due_date.isoformat(),
        "days_overdue": max((as_of - due_date).days, 0),
        "total_amount": float(total),
        "amount_paid": float(paid),
        "amount_due": float(total - paid),
    }


@app.get("/api/reports/outstanding-invoices")
@login_required
def report_outstanding_invoices():
    """Unpaid and part-paid orders, sorted by customer (ORD-016)."""
    as_of, error = _parse_as_of(request.args.get("as_of", "").strip())
    if error:
        return {"error": error}, 400
    customer_id = request.args.get("customer_id", "").strip() or None

    try:
        sql = """
            select o.id as order_id, o.order_number, o.status,
                   o.created_at as invoice_date, o.total_amount,
                   c.id as customer_id, c.name as customer_name,
                   coalesce(
                     (select sum(p.amount) from order_payments p
                       where p.order_id = o.id),
                     0
                   ) as amount_paid
            from orders o
            join customers c on c.id = o.customer_id
            where o.org_id = %s
              and o.total_amount > coalesce(
                    (select sum(p.amount) from order_payments p
                      where p.order_id = o.id),
                    0
                  )
        """
        params = [g.user["org_id"]]
        if customer_id is not None:
            sql += " and o.customer_id = %s"
            params.append(customer_id)
        sql += " order by c.name, o.created_at, o.order_number"

        terms_days = int(
            get_validation_settings(g.user["org_id"])["invoice.terms_days"]
        )
        rows = db.query(sql, tuple(params))
        invoices = [
            build_outstanding_invoice(row, as_of, terms_days) for row in rows
        ]

        # Per-customer subtotals, in the same customer order as the lines.
        customers = {}
        for invoice in invoices:
            entry = customers.setdefault(
                invoice["customer_id"],
                {
                    "customer_id": invoice["customer_id"],
                    "customer_name": invoice["customer_name"],
                    "invoice_count": 0,
                    "amount_due": Decimal("0"),
                },
            )
            entry["invoice_count"] += 1
            entry["amount_due"] += Decimal(str(invoice["amount_due"]))

        total_due = sum(
            (entry["amount_due"] for entry in customers.values()), Decimal("0")
        )
        return {
            "data": {
                "as_of": as_of.isoformat(),
                "terms_days": terms_days,
                "invoices": invoices,
                "customers": [
                    {**entry, "amount_due": float(entry["amount_due"])}
                    for entry in customers.values()
                ],
                "total_due": float(total_due),
                "overdue_count": sum(1 for i in invoices if i["days_overdue"] > 0),
            }
        }, 200

    except pg_errors.InvalidTextRepresentation:
        # A non-UUID customer_id cannot match any customer.
        return {"error": "Customer not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the outstanding invoices report")
        return {"error": "Unable to build the outstanding invoices report"}, 500


# --- Inventory disposition summary (C6, INV-010) ------------------------------
# How much stock left inventory, and why, per week, month or year:
# shipped, defective and spoilage, from the inventory_movements ledger.
# Quantities are units out (a correcting adjustment nets against them).
#
# Inventory is global supplier data, but a shipment movement names one
# organization's order. Following the C1 scoping rule, a member sees movements
# with no order or whose order is in their organization; an admin sees all.

DISPOSITION_PERIODS = ("week", "month", "year")
DISPOSITIONS = ("shipped", "defective", "spoilage")


def _period_end(start, period):
    """Last day of the week / month / year that begins on `start`."""
    if period == "week":
        return start + timedelta(days=6)
    if period == "month":
        next_month = (start.replace(day=28) + timedelta(days=4)).replace(day=1)
        return next_month - timedelta(days=1)
    return start.replace(month=12, day=31)


def build_disposition_summary(rows, period):
    """Pivot (period_start, disposition, quantity) rows into one row per period."""
    periods = {}
    for row in rows:
        start = _as_date(row["period_start"])
        entry = periods.setdefault(
            start,
            {
                "period_start": start.isoformat(),
                "period_end": _period_end(start, period).isoformat(),
                **{name: 0 for name in DISPOSITIONS},
            },
        )
        if row["disposition"] in DISPOSITIONS:
            entry[row["disposition"]] += int(row["quantity"])
    summary = [periods[key] for key in sorted(periods)]
    for entry in summary:
        entry["total"] = sum(entry[name] for name in DISPOSITIONS)
    totals = {name: sum(e[name] for e in summary) for name in DISPOSITIONS}
    totals["total"] = sum(totals.values())
    return summary, totals


@app.get("/api/reports/inventory-disposition")
@login_required
def report_inventory_disposition():
    """Units shipped, defective and spoiled per period (INV-010)."""
    period = request.args.get("period", "month").strip() or "month"
    if period not in DISPOSITION_PERIODS:
        return {"error": "period must be week, month or year"}, 400

    today = date.today()
    start, error = _parse_as_of(request.args.get("from", "").strip())
    if error:
        return {"error": "from must be a date in YYYY-MM-DD format"}, 400
    end, error = _parse_as_of(request.args.get("to", "").strip())
    if error:
        return {"error": "to must be a date in YYYY-MM-DD format"}, 400
    if not request.args.get("from", "").strip():
        start = today.replace(month=1, day=1)
    if end < start:
        return {"error": "to must be on or after from"}, 400
    item_id = request.args.get("item_id", "").strip() or None

    try:
        sql = """
            select date_trunc(%s, m.occurred_at)::date as period_start,
                   m.disposition,
                   sum(-m.quantity_delta) as quantity
            from inventory_movements m
            left join orders o on o.id = m.order_id
            where m.disposition is not null
              and m.occurred_at >= %s
              and m.occurred_at < %s
        """
        params = [period, start, end + timedelta(days=1)]
        if g.user["role"] != "admin":
            sql += " and (m.order_id is null or o.org_id = %s)"
            params.append(g.user["org_id"])
        if item_id is not None:
            sql += " and m.inventory_item_id = %s"
            params.append(item_id)
        sql += " group by 1, 2 order by 1, 2"

        rows = db.query(sql, tuple(params))
        summary, totals = build_disposition_summary(rows, period)
        return {
            "data": {
                "period": period,
                "from": start.isoformat(),
                "to": end.isoformat(),
                "periods": summary,
                "totals": totals,
            }
        }, 200

    except pg_errors.InvalidTextRepresentation:
        return {"error": "Inventory item not found"}, 404
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the inventory disposition report")
        return {"error": "Unable to build the inventory disposition report"}, 500


# --- Ticket statistics and export (C6, TKT-010/011/012/013) -------------------
# C5 (#19) owns the tickets and the ticket query (TKT-009); these reports read
# its data. C5 stores "closed" as either resolved or closed; both count as
# closed here, and "in_progress" is the class text's "being worked".

TICKET_PRIORITY_ORDER = ("urgent", "high", "medium", "low")
CLOSED_TICKET_STATUSES = ("resolved", "closed")
DAILY_STATUS_MAX_DAYS = 366


def _report_date_range(default_days):
    """(start, end, None) from ?from=&to=, or (None, None, error)."""
    today = date.today()
    raw_from = request.args.get("from", "").strip()
    raw_to = request.args.get("to", "").strip()
    try:
        end = date.fromisoformat(raw_to) if raw_to else today
        start = (
            date.fromisoformat(raw_from)
            if raw_from
            else end - timedelta(days=default_days - 1)
        )
    except ValueError:
        return None, None, "from and to must be dates in YYYY-MM-DD format"
    if end < start:
        return None, None, "to must be on or after from"
    return start, end, None


def build_open_ticket_summary(rows):
    """Current open / in-progress counts by priority and problem type (TKT-010)."""
    totals = {"open": 0, "in_progress": 0}
    by_priority = {p: {"open": 0, "in_progress": 0} for p in TICKET_PRIORITY_ORDER}
    by_type = {}
    oldest = None
    for row in rows:
        status, count = row["status"], int(row["ticket_count"])
        totals[status] += count
        by_priority.setdefault(row["priority"], {"open": 0, "in_progress": 0})
        by_priority[row["priority"]][status] += count
        entry = by_type.setdefault(
            row["problem_type"], {"open": 0, "in_progress": 0}
        )
        entry[status] += count
        reported = _as_date(row["oldest_reported_on"])
        oldest = reported if oldest is None or reported < oldest else oldest

    def with_total(name_key, name, counts):
        return {name_key: name, **counts, "total": counts["open"] + counts["in_progress"]}

    return {
        "totals": {**totals, "total": totals["open"] + totals["in_progress"]},
        "by_priority": [
            with_total("priority", name, counts) for name, counts in by_priority.items()
        ],
        "by_problem_type": sorted(
            (with_total("problem_type", name, c) for name, c in by_type.items()),
            key=lambda entry: (-entry["total"], entry["problem_type"].lower()),
        ),
        "oldest_reported_on": oldest.isoformat() if oldest else None,
    }


def _average(total, count):
    return round(total / count, 1) if count else None


def build_ticket_problem_periods(rows, period):
    """Tickets reported per period and type, with average days to close (TKT-011)."""
    periods = {}
    for row in rows:
        start = _as_date(row["period_start"])
        entry = periods.setdefault(
            start,
            {
                "period_start": start.isoformat(),
                "period_end": _period_end(start, period).isoformat(),
                "reported": 0,
                "closed": 0,
                "_days": 0,
                "by_problem_type": [],
            },
        )
        reported, closed = int(row["reported"]), int(row["closed"])
        days = int(row["days_to_close"] or 0)
        entry["reported"] += reported
        entry["closed"] += closed
        entry["_days"] += days
        entry["by_problem_type"].append(
            {
                "problem_type": row["problem_type"],
                "reported": reported,
                "closed": closed,
                "average_days_to_close": _average(days, closed),
            }
        )

    summary, all_reported, all_closed, all_days = [], 0, 0, 0
    for start in sorted(periods):
        entry = periods[start]
        days = entry.pop("_days")
        entry["average_days_to_close"] = _average(days, entry["closed"])
        entry["by_problem_type"].sort(
            key=lambda e: (-e["reported"], e["problem_type"].lower())
        )
        all_reported += entry["reported"]
        all_closed += entry["closed"]
        all_days += days
        summary.append(entry)
    totals = {
        "reported": all_reported,
        "closed": all_closed,
        "average_days_to_close": _average(all_days, all_closed),
    }
    return summary, totals


def build_daily_ticket_counts(history, start, end):
    """Tickets open and being worked at the end of each day (TKT-012).

    `history` is every status change up to the end of `end`, ordered by
    time. A ticket's status on a day is its latest status at the end of that
    day (UTC). Averages are over every day in the range, including days with
    zero tickets.
    """
    events = sorted(
        (
            (_utc_datetime(row["changed_at"]), str(row["ticket_id"]), row["to_status"])
            for row in history
        ),
        key=lambda event: event[0],
    )
    status_of, index, days = {}, 0, []
    day = start
    while day <= end:
        day_end = datetime.combine(day + timedelta(days=1), datetime.min.time(), timezone.utc)
        while index < len(events) and events[index][0] < day_end:
            _, ticket_id, status = events[index]
            status_of[ticket_id] = status
            index += 1
        counts = {"open": 0, "in_progress": 0}
        for status in status_of.values():
            if status in counts:
                counts[status] += 1
        days.append({"date": day.isoformat(), **counts})
        day += timedelta(days=1)

    count = len(days)
    return {
        "days": days,
        "average_open": round(sum(d["open"] for d in days) / count, 2),
        "average_in_progress": round(sum(d["in_progress"] for d in days) / count, 2),
    }


def _utc_datetime(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


@app.get("/api/reports/tickets/open-summary")
@login_required
def report_open_tickets():
    """Tickets open or being worked right now (TKT-010)."""
    try:
        rows = db.query(
            """
            select t.status, t.priority, t.problem_type,
                   count(*) as ticket_count,
                   min(t.reported_on) as oldest_reported_on
            from trouble_tickets t
            where t.org_id = %s and t.status in ('open', 'in_progress')
            group by t.status, t.priority, t.problem_type
            """,
            (g.user["org_id"],),
        )
        return {"data": build_open_ticket_summary(rows)}, 200
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the open ticket summary")
        return {"error": "Unable to build the open ticket summary"}, 500


@app.get("/api/reports/tickets/problems")
@login_required
def report_ticket_problems():
    """Problems reported per week/month/year and average time to close (TKT-011)."""
    period = request.args.get("period", "month").strip() or "month"
    if period not in DISPOSITION_PERIODS:
        return {"error": "period must be week, month or year"}, 400
    start, end, error = _report_date_range(default_days=365)
    if error:
        return {"error": error}, 400

    try:
        rows = db.query(
            """
            select date_trunc(%s, t.reported_on)::date as period_start,
                   t.problem_type,
                   count(*) as reported,
                   count(*) filter (
                     where t.status in ('resolved', 'closed') and t.resolved_at is not null
                   ) as closed,
                   sum(
                     (t.resolved_at at time zone 'UTC')::date - t.reported_on
                   ) filter (
                     where t.status in ('resolved', 'closed') and t.resolved_at is not null
                   ) as days_to_close
            from trouble_tickets t
            where t.org_id = %s and t.reported_on >= %s and t.reported_on <= %s
            group by 1, 2
            order by 1, 2
            """,
            (period, g.user["org_id"], start, end),
        )
        summary, totals = build_ticket_problem_periods(rows, period)
        return {
            "data": {
                "period": period,
                "from": start.isoformat(),
                "to": end.isoformat(),
                "periods": summary,
                "totals": totals,
            }
        }, 200
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the ticket problems report")
        return {"error": "Unable to build the ticket problems report"}, 500


@app.get("/api/reports/tickets/daily-status")
@login_required
def report_ticket_daily_status():
    """Average tickets open and being worked per day (TKT-012)."""
    start, end, error = _report_date_range(default_days=30)
    if error:
        return {"error": error}, 400
    if (end - start).days + 1 > DAILY_STATUS_MAX_DAYS:
        return {"error": f"Pick a range of at most {DAILY_STATUS_MAX_DAYS} days"}, 400

    try:
        history = db.query(
            """
            select h.ticket_id, h.to_status, h.changed_at
            from ticket_status_history h
            where h.org_id = %s and h.changed_at < %s
            order by h.changed_at, h.id
            """,
            (
                g.user["org_id"],
                datetime.combine(end + timedelta(days=1), datetime.min.time(), timezone.utc),
            ),
        )
        result = build_daily_ticket_counts(history, start, end)
        return {
            "data": {"from": start.isoformat(), "to": end.isoformat(), **result}
        }, 200
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to build the daily ticket status report")
        return {"error": "Unable to build the daily ticket status report"}, 500


TICKET_CSV_COLUMNS = (
    ("Ticket", "ticket_number"),
    ("Status", "status"),
    ("Priority", "priority"),
    ("Problem type", "problem_type"),
    ("Title", "title"),
    ("Description", "description"),
    ("Reporter type", "reporter_kind"),
    ("Reported by", "reporter_name"),
    ("Customer", "customer_name"),
    ("Order", "order_number"),
    ("Tracking number", "tracking_number"),
    ("Source", "source_module"),
    ("Reported on", "reported_on"),
    ("Detected on", "detected_on"),
    ("Resolved on", "resolved_on"),
    ("Resolution", "resolution"),
)


def _csv_cell(value):
    """A cell value that a spreadsheet will not run as a formula."""
    if value is None:
        return ""
    text = value.isoformat() if hasattr(value, "isoformat") else str(value)
    if text[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + text
    return text


def build_tickets_csv(rows):
    """CSV text for the ticket export (TKT-013), with a BOM so Excel reads UTF-8."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow([header for header, _ in TICKET_CSV_COLUMNS])
    for row in rows:
        ticket = dict(row)
        if ticket.get("status") in CLOSED_TICKET_STATUSES:
            ticket["status"] = "closed"
        resolved_at = ticket.get("resolved_at")
        ticket["resolved_on"] = (
            _utc_datetime(resolved_at).date() if resolved_at else None
        )
        writer.writerow([_csv_cell(ticket.get(key)) for _, key in TICKET_CSV_COLUMNS])
    return "\ufeff" + buffer.getvalue()


@app.get("/api/reports/tickets/export.csv")
@login_required
def export_tickets_csv():
    """The ticket query (TKT-009 filters) as a spreadsheet file (TKT-013)."""
    try:
        where, params = ticket_routes._filters(request.args)
    except BadRequest as error:
        return {"error": error.description}, 400

    try:
        rows = db.query(
            ticket_store.TICKET_SELECT
            + f" where {where} order by t.reported_on desc, t.ticket_number desc",
            params,
        )
    except psycopg.OperationalError:
        return {"error": "Database is unavailable"}, 503
    except Exception:
        app.logger.exception("Unable to export tickets")
        return {"error": "Unable to export tickets"}, 500

    filename = f"trouble-tickets-{date.today().isoformat()}.csv"
    return Response(
        build_tickets_csv(rows),
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


ticket_routes.register(app, login_required, require_role)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
