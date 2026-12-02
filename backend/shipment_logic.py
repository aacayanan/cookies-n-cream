"""Shipment validation, serialization and shared vocabulary (C4).

Pure helpers for the shipment module: no Flask imports, no request handling.
The routes live in ``app.py``; everything that can be decided without a
request lives here, so it can be unit-tested on its own.

Requirement coverage: SHP-001..SHP-011, SHP-014, GEN-030, NB-004.
"""

# --- Vocabulary ------------------------------------------------------------

# The shipment_status enum, mirrored here so the API can reject an unknown
# status before it reaches the database.
SHIPMENT_STATUSES = (
    "pending",
    "packed",
    "shipped",
    "in_transit",
    "delivered",
    "delayed",
    "cancelled",
)

# DEC-010 (valid status transitions) is still open. This table is the C4
# interpretation, recorded in DEC-022: a shipment moves forward through the
# workflow, may be held as delayed, and terminal states accept nothing.
STATUS_TRANSITIONS = {
    "pending": ("packed", "cancelled"),
    "packed": ("shipped", "cancelled"),
    "shipped": ("in_transit", "delivered", "delayed"),
    "in_transit": ("delivered", "delayed"),
    "delayed": ("in_transit", "delivered"),
    "delivered": (),
    "cancelled": (),
}

# DEC-002 gives a member "read + update" on shipments, with the example
# "acknowledge/receipt". These are the customer-observable outcomes, so these
# are the only statuses a member may set.
MEMBER_SETTABLE_STATUSES = ("delivered", "delayed")

# SHP-006: a vendor rating is preferred / OK / poor.
VENDOR_RATINGS = ("preferred", "ok", "poor")

# SHP-008: a shipment box is lost or damaged.
LOSS_DAMAGE_TYPES = ("lost", "damaged")

# The shipping catalogue collections, and whether they are org-scoped.
# regions is global (geography, like product_flavors); the rest are one
# organization's commercial arrangements.
CATALOGUES = {
    "regions": {"org_scoped": False, "table": "regions"},
    "methods": {"org_scoped": True, "table": "shipping_methods"},
    "vendors": {"org_scoped": True, "table": "shipping_vendors"},
    "rates": {"org_scoped": True, "table": "shipping_rates"},
}


def allowed_transitions(status):
    """The statuses a shipment may move to from `status`."""
    return STATUS_TRANSITIONS.get(status, ())


def can_transition(current, target):
    """True when `current` → `target` is an allowed status change."""
    return target in allowed_transitions(current)


def member_may_set_status(current, target, role):
    """True when `role` may move a shipment to `target` (DEC-002, DEC-022).

    An admin may apply any allowed transition. A member may only acknowledge
    receipt or report a delay.
    """
    if not can_transition(current, target):
        return False
    if role == "admin":
        return True
    return target in MEMBER_SETTABLE_STATUSES


def describe_transitions(status):
    """A human-readable list of the allowed next statuses."""
    allowed = allowed_transitions(status)
    if not allowed:
        return "none"
    return ", ".join(allowed)


# --- Payload validation ----------------------------------------------------


def _text(value):
    """Trim a JSON string field, treating anything else as empty."""
    return value.strip() if isinstance(value, str) else ""


def _number(value):
    """Parse a non-negative number, or None when it is not one."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if number >= 0 else None
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
        return number if number >= 0 else None
    return None


def validate_create_payload(request_data):
    """Return (payload, None) or (None, error message).

    The payload is the shipment to create: an order, and one or more boxes.
    Each box names a shipping method and a vendor, and carries the order
    lines it ships with their quantities.

    The shipping cost is deliberately absent: it is derived from the
    maintained rates on the server, so a client-supplied cost is ignored
    rather than trusted (the same rule C3 applies to order totals).
    """
    if not isinstance(request_data, dict):
        return None, "An order and at least one box are required"

    order_id = _text(request_data.get("order_id"))
    if not order_id:
        return None, "Order is required"

    raw_boxes = request_data.get("boxes")
    if not isinstance(raw_boxes, list) or not raw_boxes:
        return None, "At least one box is required"

    boxes = []
    for index, raw_box in enumerate(raw_boxes):
        if not isinstance(raw_box, dict):
            return None, f"Box {index + 1} is not valid"

        method_id = _text(raw_box.get("shipping_method_id"))
        vendor_id = _text(raw_box.get("shipping_vendor_id"))
        if not method_id:
            return None, f"Box {index + 1} needs a shipping method"
        if not vendor_id:
            return None, f"Box {index + 1} needs a shipping vendor"

        raw_items = raw_box.get("items")
        if not isinstance(raw_items, list) or not raw_items:
            return None, f"Box {index + 1} needs at least one order line"

        items = []
        for raw_item in raw_items:
            if not isinstance(raw_item, dict):
                return None, f"Box {index + 1} has an invalid order line"

            order_item_id = _text(raw_item.get("order_item_id"))
            if not order_item_id:
                return None, f"Box {index + 1} has an order line without an id"

            quantity = raw_item.get("quantity")
            if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
                return None, f"Box {index + 1} has an order line without a quantity"

            items.append({"order_item_id": order_item_id, "quantity": quantity})

        boxes.append(
            {
                "shipping_method_id": method_id,
                "shipping_vendor_id": vendor_id,
                "notes": _text(raw_box.get("notes")) or None,
                "items": items,
            }
        )

    payload = {
        "order_id": order_id,
        "boxes": boxes,
        "reshipment_of_shipment_id": _text(
            request_data.get("reshipment_of_shipment_id")
        )
        or None,
        "carrier": _text(request_data.get("carrier")) or None,
        "tracking_number": _text(request_data.get("tracking_number")) or None,
        "estimated_delivery_date": _text(
            request_data.get("estimated_delivery_date")
        )
        or None,
    }
    return payload, None


def validate_update_payload(request_data):
    """Return (payload, None) or (None, error message).

    The fields an admin may change on an existing shipment. A client-supplied
    shipping_cost is ignored — the cost comes from the rates.
    """
    if not isinstance(request_data, dict):
        return None, "No changes were provided"

    payload = {}

    if "status" in request_data:
        status = _text(request_data.get("status"))
        if status not in SHIPMENT_STATUSES:
            return None, "Status is not valid"
        payload["status"] = status

    if "tracking_number" in request_data:
        payload["tracking_number"] = _text(request_data.get("tracking_number")) or None
    if "carrier" in request_data:
        payload["carrier"] = _text(request_data.get("carrier")) or None
    if "estimated_delivery_date" in request_data:
        payload["estimated_delivery_date"] = (
            _text(request_data.get("estimated_delivery_date")) or None
        )
    if "notes" in request_data:
        payload["notes"] = _text(request_data.get("notes")) or None

    if not payload:
        return None, "No changes were provided"

    return payload, None


def validate_event_payload(request_data):
    """Return (payload, None) or (None, error message).

    An event appended to the activity history (NB-004). A member may post a
    note only; an admin may post a status event as well.
    """
    if not isinstance(request_data, dict):
        return None, "An event needs a note"

    notes = _text(request_data.get("notes"))
    status = _text(request_data.get("status"))
    location = _text(request_data.get("location"))

    if status and status not in SHIPMENT_STATUSES:
        return None, "Status is not valid"
    if not status and not notes and not location:
        return None, "An event needs a status, a location or a note"

    return {
        "status": status or None,
        "location": location or None,
        "notes": notes or None,
    }, None


def validate_loss_damage_payload(request_data):
    """Return (payload, None) or (None, error message).

    A lost or damaged box: the problem, the vendor and the cost (SHP-008).
    """
    if not isinstance(request_data, dict):
        return None, "A problem, a vendor and a cost are required"

    problem_type = _text(request_data.get("problem_type"))
    if problem_type not in LOSS_DAMAGE_TYPES:
        return None, "Problem type must be 'lost' or 'damaged'"

    description = _text(request_data.get("description"))
    if not description:
        return None, "Description is required"

    vendor_id = _text(request_data.get("shipping_vendor_id"))
    if not vendor_id:
        return None, "Shipping vendor is required"

    cost = _number(request_data.get("cost"))
    if cost is None:
        return None, "Cost must be a number of zero or more"

    return {
        "problem_type": problem_type,
        "description": description,
        "shipping_vendor_id": vendor_id,
        "cost": cost,
        "shipment_box_id": _text(request_data.get("shipment_box_id")) or None,
    }, None


def validate_catalogue_payload(collection, request_data):
    """Return (payload, None) or (None, error message).

    The maintained shipping catalogue (SHP-004/005/006). Each collection has
    its own fields; `regions` is global, the rest belong to the caller's
    organization.
    """
    if collection not in CATALOGUES:
        return None, "Unknown catalogue"
    if not isinstance(request_data, dict):
        return None, "Name is required"

    name = _text(request_data.get("name"))
    if not name:
        return None, "Name is required"

    payload = {"name": name}

    if collection == "regions":
        payload["description"] = _text(request_data.get("description")) or None
        payload["is_active"] = request_data.get("is_active", True)
        return payload, None

    if collection == "methods":
        shipping_type = _text(request_data.get("shipping_type"))
        if not shipping_type:
            return None, "Shipping type is required"
        region_id = _text(request_data.get("region_id"))
        if not region_id:
            return None, "Region is required"
        payload["shipping_type"] = shipping_type
        payload["region_id"] = region_id
        payload["description"] = _text(request_data.get("description")) or None
        payload["is_active"] = request_data.get("is_active", True)
        return payload, None

    if collection == "vendors":
        shipping_type = _text(request_data.get("shipping_type"))
        if not shipping_type:
            return None, "Shipping type is required"
        region_id = _text(request_data.get("region_id"))
        if not region_id:
            return None, "Region is required"
        rating = _text(request_data.get("rating")) or "ok"
        if rating not in VENDOR_RATINGS:
            return None, "Rating must be 'preferred', 'ok' or 'poor'"
        payload["shipping_type"] = shipping_type
        payload["region_id"] = region_id
        payload["rating"] = rating
        payload["is_active"] = request_data.get("is_active", True)
        return payload, None

    # rates
    vendor_id = _text(request_data.get("shipping_vendor_id"))
    method_id = _text(request_data.get("shipping_method_id"))
    region_id = _text(request_data.get("region_id"))
    if not vendor_id:
        return None, "Shipping vendor is required"
    if not method_id:
        return None, "Shipping method is required"
    if not region_id:
        return None, "Region is required"

    rate = _number(request_data.get("rate"))
    if rate is None:
        return None, "Rate must be a number of zero or more"

    payload["shipping_vendor_id"] = vendor_id
    payload["shipping_method_id"] = method_id
    payload["region_id"] = region_id
    payload["rate"] = rate
    payload["effective_from"] = _text(request_data.get("effective_from")) or None
    payload["is_active"] = request_data.get("is_active", True)
    return payload, None


# --- Serialization ---------------------------------------------------------


def _iso(value):
    """Serialize a timestamp for JSON; tests may seed plain strings."""
    return value.isoformat() if hasattr(value, "isoformat") else value


def format_date(value):
    """Serialize a date as a plain YYYY-MM-DD string.

    psycopg hands back a `date` column as a datetime, which would reach the
    frontend as a full timestamp. A date is kept a date.
    """
    if value is None:
        return None
    if hasattr(value, "date") and not isinstance(value, str):
        # A datetime carries a date; a plain date does not need the extra.
        try:
            return value.date().isoformat()
        except AttributeError:
            pass
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def serialize_shipment(row):
    """One shipment in the shape the frontend consumes."""
    return {
        "id": str(row["id"]),
        "order_id": str(row["order_id"]),
        "status": row["status"],
        "carrier": row["carrier"],
        "tracking_number": row["tracking_number"],
        "shipped_at": _iso(row["shipped_at"]),
        "estimated_delivery_date": format_date(row["estimated_delivery_date"]),
        "delivered_at": _iso(row["delivered_at"]),
        "payment_received_at": _iso(row["payment_received_at"]),
        "shipping_cost": float(row["shipping_cost"]) if row["shipping_cost"] else 0.0,
        "destination": {
            "address_line_1": row["destination_address_line_1"],
            "address_line_2": row["destination_address_line_2"],
            "city": row["destination_city"],
            "state": row["destination_state"],
            "postal_code": row["destination_postal_code"],
            "region_id": str(row["destination_region_id"])
            if row["destination_region_id"]
            else None,
        },
        "reshipment_of_shipment_id": str(row["reshipment_of_shipment_id"])
        if row["reshipment_of_shipment_id"]
        else None,
        "created_at": _iso(row["created_at"]),
        "updated_at": _iso(row["updated_at"]),
    }


def serialize_box(row):
    """One shipment box, with the method and vendor it travels by."""
    return {
        "id": str(row["id"]),
        "box_number": row["box_number"],
        "shipping_method_id": str(row["shipping_method_id"]),
        "shipping_method_name": row.get("shipping_method_name"),
        "shipping_vendor_id": str(row["shipping_vendor_id"]),
        "shipping_vendor_name": row.get("shipping_vendor_name"),
        "shipping_vendor_rating": row.get("shipping_vendor_rating"),
        "shipping_cost": float(row["shipping_cost"]) if row["shipping_cost"] else 0.0,
        "notes": row["notes"],
    }


def serialize_event(row):
    """One entry in the shipment's activity history (NB-004)."""
    return {
        "id": str(row["id"]),
        "status": row["status"],
        "location": row["location"],
        "notes": row["notes"],
        "occurred_at": _iso(row["occurred_at"]),
        "created_by": str(row["created_by"]) if row["created_by"] else None,
    }


def serialize_loss_damage(row):
    """One lost-or-damaged box record (SHP-008)."""
    return {
        "id": str(row["id"]),
        "shipment_id": str(row["shipment_id"]),
        "shipment_box_id": str(row["shipment_box_id"])
        if row["shipment_box_id"]
        else None,
        "problem_type": row["problem_type"],
        "description": row["description"],
        "shipping_vendor_id": str(row["shipping_vendor_id"]),
        "shipping_vendor_name": row.get("shipping_vendor_name"),
        "cost": float(row["cost"]) if row["cost"] else 0.0,
        "ticket_id": str(row["ticket_id"]) if row["ticket_id"] else None,
        "ticket_number": row.get("ticket_number"),
        "reported_at": _iso(row["reported_at"]),
    }


def serialize_catalogue_row(collection, row):
    """One catalogue row, shaped for the collection it belongs to."""
    # A rate is identified by what it prices rather than by a name, so it
    # does not share the named collections' shape.
    if collection == "rates":
        return {
            "id": str(row["id"]),
            "shipping_vendor_id": str(row["shipping_vendor_id"]),
            "shipping_method_id": str(row["shipping_method_id"]),
            "region_id": str(row["region_id"]) if row["region_id"] else None,
            "region_name": row.get("region_name"),
            "rate": float(row["rate"]) if row["rate"] else 0.0,
            "effective_from": format_date(row["effective_from"]),
            "is_active": row["is_active"],
            "created_at": _iso(row["created_at"]),
            "updated_at": _iso(row["updated_at"]),
        }

    base = {
        "id": str(row["id"]),
        "name": row["name"],
        "is_active": row["is_active"],
        "created_at": _iso(row["created_at"]),
        "updated_at": _iso(row["updated_at"]),
    }

    if collection == "regions":
        base["description"] = row["description"]
        base["sort_order"] = row["sort_order"]
        base["region_name"] = row.get("region_name")
        return base

    if collection == "methods":
        base["shipping_type"] = row["shipping_type"]
        base["region_id"] = str(row["region_id"]) if row["region_id"] else None
        base["region_name"] = row.get("region_name")
        base["description"] = row["description"]
        return base

    # vendors
    base["shipping_type"] = row["shipping_type"]
    base["region_id"] = str(row["region_id"]) if row["region_id"] else None
    base["region_name"] = row.get("region_name")
    base["rating"] = row["rating"]
    return base


# --- Address comparison (GEN-030) -----------------------------------------


# The shipping-address fields a shipped destination is made of. A change to
# any of them after a shipment exists is rejected.
SHIPPING_ADDRESS_FIELDS = (
    "address_line_1",
    "address_line_2",
    "city",
    "state",
    "postal_code",
    "region_id",
)


def shipping_address_changed(stored, incoming):
    """True when the incoming shipping address differs from the stored one.

    `stored` and `incoming` are address dicts keyed by the fields above.
    A missing field on either side counts as None, so an omitted field is
    treated as a cleared one.
    """
    if stored is None:
        stored = {}
    if incoming is None:
        incoming = {}

    for field in SHIPPING_ADDRESS_FIELDS:
        before = stored.get(field) or None
        after = incoming.get(field) or None
        if str(before) != str(after):
            return True
    return False
