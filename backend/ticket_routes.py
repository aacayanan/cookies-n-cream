"""Authenticated ticket lifecycle, lookup, and problem-guide endpoints."""

from datetime import date, datetime, time, timezone
from uuid import UUID

import psycopg
from flask import Blueprint, current_app, g, request
from werkzeug.exceptions import BadRequest, Forbidden, NotFound

import db
import ticket_store


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _uuid(value, field):
    try:
        return str(UUID(str(value)))
    except (ValueError, TypeError):
        raise BadRequest(f"{field} must be a valid ID") from None


def _date(value, field):
    if value in (None, ""):
        return None
    try:
        return date.fromisoformat(value)
    except (ValueError, TypeError):
        raise BadRequest(f"{field} must be a valid date") from None


def _payload():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise BadRequest("A JSON object is required")
    return data


def _reporter(cur, reporter_kind, customer_id):
    if reporter_kind not in ("internal", "customer"):
        raise BadRequest("Choose an internal or customer reporter")
    customer_id = customer_id or None
    reporter_name = None
    if customer_id is not None:
        customer_id = _uuid(customer_id, "Customer")
        cur.execute(
            "select name from customers where id = %s and org_id = %s for key share",
            (customer_id, g.user["org_id"]),
        )
        customer = cur.fetchone()
        if customer is None:
            raise NotFound("Customer not found")
        if reporter_kind == "customer":
            reporter_name = customer["name"]
    elif reporter_kind == "customer":
        raise BadRequest("Select the reporting customer")

    return reporter_kind, customer_id, reporter_name


def _classification(cur, typical_problem_id, problem_type):
    typical_problem_id = typical_problem_id or None
    problem_type = _text(problem_type)
    if typical_problem_id is not None:
        typical_problem_id = _uuid(typical_problem_id, "Typical problem")
        cur.execute(
            "select name from ticket_typical_problems where id = %s and org_id = %s for key share",
            (typical_problem_id, g.user["org_id"]),
        )
        problem = cur.fetchone()
        if problem is None:
            raise NotFound("Typical problem not found")
        problem_type = problem["name"]
    if not problem_type:
        raise BadRequest("Problem type is required")

    return typical_problem_id, problem_type


def _manual_fields(cur, data):
    title = _text(data.get("title"))
    description = _text(data.get("description"))
    if not title or not description:
        raise BadRequest("Title and description are required")
    reporter_kind, customer_id, reporter_name = _reporter(
        cur, data.get("reporter_kind", "internal"), data.get("customer_id"),
    )
    typical_problem_id, problem_type = _classification(
        cur, data.get("typical_problem_id"), data.get("problem_type"),
    )
    priority = data.get("priority", "medium")
    if priority not in ticket_store.PRIORITIES:
        raise BadRequest("Choose a valid priority")

    return {
        "title": title,
        "description": description,
        "reporter_kind": reporter_kind,
        "reporter_name": reporter_name,
        "customer_id": customer_id,
        "typical_problem_id": typical_problem_id,
        "problem_type": problem_type,
        "priority": priority,
        "reported_on": _date(data.get("reported_on"), "Reported date"),
        "detected_on": _date(data.get("detected_on"), "Detected date"),
    }


def _ticket(cur, ticket_id, *, lock=False):
    query = ticket_store.TICKET_SELECT + " where t.id = %s and t.org_id = %s"
    if lock:
        query += " for update of t"
    cur.execute(query, (_uuid(ticket_id, "Ticket"), g.user["org_id"]))
    row = cur.fetchone()
    if row is None:
        raise NotFound("Ticket not found")
    return row


def _filters(args):
    conditions = ["t.org_id = %s"]
    params = [g.user["org_id"]]
    customer = _text(args.get("customer"))
    if customer:
        conditions.append(
            """(strpos(lower(coalesce(c.name, '')), lower(%s)) > 0
               or (t.reporter_kind = 'customer'
                   and strpos(lower(t.reporter_name), lower(%s)) > 0))"""
        )
        params.extend([customer, customer])
    problem_type = _text(args.get("problem_type"))
    if problem_type:
        conditions.append("lower(t.problem_type) = lower(%s)")
        params.append(problem_type)

    status = args.get("status")
    if status:
        if status not in ticket_store.STATUSES:
            raise BadRequest("Choose a valid status")
        statuses = ["closed", "resolved"] if status == "closed" else [status]
        conditions.append("t.status = any(%s::public.ticket_status[])")
        params.append(statuses)

    date_fields = {"reported": "t.reported_on", "resolved": "(t.resolved_at at time zone 'UTC')::date"}
    for name, column in date_fields.items():
        start = _date(args.get(f"{name}_from"), f"{name.title()} start date")
        end = _date(args.get(f"{name}_to"), f"{name.title()} end date")
        exact = _date(args.get(f"{name}_on"), f"{name.title()} date")
        if start and end and start > end:
            raise BadRequest(f"{name.title()} start date must be on or before the end date")
        for operator, value in ((">=", start), ("<=", end), ("=", exact)):
            if value is not None:
                conditions.append(f"{column} {operator} %s")
                params.append(value)
    return " and ".join(conditions), tuple(params)


def _lifecycle(data, ticket):
    current_status = "closed" if ticket["status"] == "resolved" else ticket["status"]
    status = data.get("status", current_status)
    if status not in ticket_store.STATUSES:
        raise BadRequest("Choose Open, Being worked, or Closed")

    resolution = ticket["resolution"]
    if "resolution" in data:
        resolution = _text(data["resolution"]) or None
    if status != "closed":
        if data.get("resolved_on"):
            raise BadRequest("A resolved date requires a closed ticket")
        return status, resolution, None

    if (current_status != "closed" or "resolution" in data) and resolution is None:
        raise BadRequest("Enter a resolution before closing the ticket")
    resolved_on = _date(data.get("resolved_on"), "Resolved date")
    if resolved_on is None and ticket["resolved_at"] is not None:
        return status, resolution, ticket["resolved_at"]
    resolved_at = datetime.now(timezone.utc)
    if resolved_on is not None:
        resolved_at = datetime.combine(resolved_on, time.min, tzinfo=timezone.utc)
    return status, resolution, resolved_at


def register(app, login_required, require_role):
    tickets = Blueprint("tickets", __name__)

    @tickets.errorhandler(BadRequest)
    @tickets.errorhandler(Forbidden)
    @tickets.errorhandler(NotFound)
    def request_error(error):
        return {"error": error.description}, error.code

    @tickets.errorhandler(psycopg.errors.UniqueViolation)
    def duplicate_guide_entry(_error):
        return {"error": "That problem or action already exists"}, 409

    @tickets.errorhandler(psycopg.OperationalError)
    def database_unavailable(_error):
        return {"error": "Database is unavailable"}, 503

    @tickets.errorhandler(psycopg.Error)
    def database_error(_error):
        current_app.logger.exception("Trouble ticket database operation failed")
        return {"error": "Unable to save or retrieve trouble ticket data"}, 502

    @tickets.get("/api/trouble-tickets")
    @login_required
    @require_role("admin", "member")
    def list_tickets():
        where, params = _filters(request.args)
        rows = db.query(
            ticket_store.TICKET_SELECT + f" where {where} order by t.reported_on desc, t.ticket_number desc",
            params,
        )
        return {"data": [ticket_store.serialize(row) for row in rows]}

    @tickets.get("/api/trouble-tickets/<ticket_id>")
    @login_required
    @require_role("admin", "member")
    def get_ticket(ticket_id):
        with db.transaction() as cur:
            row = _ticket(cur, ticket_id)
        return {"data": ticket_store.serialize(row)}

    @tickets.post("/api/trouble-tickets")
    @login_required
    @require_role("admin", "member")
    def create_ticket():
        data = _payload()
        with db.transaction() as cur:
            new = ticket_store.insert_ticket(cur, g.user, **_manual_fields(cur, data))
            row = _ticket(cur, new["id"])
        return {"data": ticket_store.serialize(row)}, 201

    @tickets.patch("/api/trouble-tickets/<ticket_id>")
    @login_required
    @require_role("admin", "member")
    def update_ticket(ticket_id):
        data = _payload()
        admin = g.user["role"] == "admin"
        lifecycle_fields = {"status", "resolution", "resolved_on"}
        reporter_fields = {"reporter_kind", "customer_id"}
        report_fields = {"title", "description", "priority", "reported_on", "detected_on"} | reporter_fields
        classification_fields = {"problem_type", "typical_problem_id"}
        if not data.keys() <= (lifecycle_fields | report_fields | classification_fields):
            raise BadRequest("The request contains fields that cannot be edited")

        with db.transaction() as cur:
            row = _ticket(cur, ticket_id, lock=True)
            if not admin and (str(row["created_by"]) != str(g.user["id"]) or row["source_module"] != "manual"):
                raise Forbidden("You can edit only your own manual tickets")
            if not admin and data.keys() & lifecycle_fields:
                raise Forbidden("Only an administrator can update the ticket lifecycle")
            if row["source_module"] != "manual" and data.keys() & report_fields:
                raise BadRequest("The original module report is read-only")

            updates = {}
            for field in data.keys() & {"title", "description"}:
                updates[field] = _text(data[field])
                if not updates[field]:
                    raise BadRequest("Title and description cannot be blank")
            for field in data.keys() & {"reported_on", "detected_on"}:
                updates[field] = _date(data[field], field.replace("_on", "").title() + " date")
                if field == "reported_on" and updates[field] is None:
                    raise BadRequest("Reported date is required")
            if "priority" in data:
                if data["priority"] not in ticket_store.PRIORITIES:
                    raise BadRequest("Choose a valid priority")
                updates["priority"] = data["priority"]
            if data.keys() & reporter_fields:
                reporter, customer_id, name = _reporter(
                    cur, data.get("reporter_kind", row["reporter_kind"]),
                    data.get("customer_id", row["customer_id"]),
                )
                if reporter == "internal":
                    if row["reporter_kind"] == "internal":
                        name = row["reporter_name"]
                    elif row["created_by"] is not None:
                        cur.execute(
                            """
                            select coalesce(nullif(btrim(p.full_name), ''), u.email) as name
                            from profiles p join users u on u.id = p.id
                            where p.id = %s and p.org_id = %s
                            """,
                            (row["created_by"], g.user["org_id"]),
                        )
                        author = cur.fetchone()
                        name = author["name"] if author is not None else None
                updates.update(reporter_kind=reporter, customer_id=customer_id, reporter_name=name)
            if data.keys() & classification_fields:
                problem_id, problem_type = _classification(
                    cur, data.get("typical_problem_id"), data.get("problem_type", row["problem_type"]),
                )
                updates.update(problem_type=problem_type, typical_problem_id=problem_id)
            if lifecycle_fields & data.keys():
                status, resolution, resolved_at = _lifecycle(data, row)
                updates.update(status=status, resolution=resolution, resolved_at=resolved_at)
            reported = updates.get("reported_on", row["reported_on"])
            resolved = ticket_store.utc_date(updates.get("resolved_at", row["resolved_at"]))
            if resolved is not None and resolved < reported:
                raise BadRequest("Resolved date cannot be before the reported date")
            if updates:
                assignments = ", ".join(f"{field} = %s" for field in updates)
                cur.execute(
                    f"update trouble_tickets set {assignments} where id = %s and org_id = %s",
                    (*updates.values(), row["id"], g.user["org_id"]),
                )
            row = _ticket(cur, row["id"])
        return {"data": ticket_store.serialize(row)}

    @tickets.delete("/api/trouble-tickets/<ticket_id>")
    @login_required
    @require_role("admin")
    def delete_ticket(ticket_id):
        rows = db.query(
            "delete from trouble_tickets where id = %s and org_id = %s returning id",
            (_uuid(ticket_id, "Ticket"), g.user["org_id"]),
        )
        if not rows:
            raise NotFound("Ticket not found")
        return "", 204

    @tickets.get("/api/ticket-problems")
    @login_required
    @require_role("admin", "member")
    def list_problems():
        rows = db.query(
            """
            select p.id::text, p.name, coalesce((
                select jsonb_agg(jsonb_build_object('id', a.id, 'action', a.action) order by a.action, a.id)
                from ticket_recommended_actions a where a.problem_id = p.id
            ), '[]'::jsonb) as actions
            from ticket_typical_problems p where p.org_id = %s order by p.name, p.id
            """,
            (g.user["org_id"],),
        )
        return {"data": rows}

    @tickets.post("/api/ticket-problems")
    @tickets.patch("/api/ticket-problems/<problem_id>")
    @tickets.delete("/api/ticket-problems/<problem_id>")
    @login_required
    @require_role("admin")
    def change_problem(problem_id=None):
        if request.method == "DELETE":
            rows = db.query(
                "delete from ticket_typical_problems where id = %s and org_id = %s returning id",
                (_uuid(problem_id, "Typical problem"), g.user["org_id"]),
            )
        else:
            name = _text(_payload().get("name"))
            if not name:
                raise BadRequest("Problem name is required")
            if problem_id is None:
                rows = db.query(
                    "insert into ticket_typical_problems (org_id, name) values (%s, %s) returning id::text, name",
                    (g.user["org_id"], name),
                )
            else:
                rows = db.query(
                    "update ticket_typical_problems set name = %s where id = %s and org_id = %s returning id::text, name",
                    (name, _uuid(problem_id, "Typical problem"), g.user["org_id"]),
                )
        if not rows:
            raise NotFound("Typical problem not found")
        if request.method == "DELETE":
            return "", 204
        return {"data": rows[0]}, 201 if problem_id is None else 200

    @tickets.post("/api/ticket-problems/<problem_id>/actions")
    @tickets.patch("/api/ticket-problems/<problem_id>/actions/<action_id>")
    @tickets.delete("/api/ticket-problems/<problem_id>/actions/<action_id>")
    @login_required
    @require_role("admin")
    def change_action(problem_id, action_id=None):
        problem_id = _uuid(problem_id, "Typical problem")
        org_id = g.user["org_id"]
        if request.method == "DELETE":
            rows = db.query(
                """
                delete from ticket_recommended_actions a using ticket_typical_problems p
                where a.id = %s and a.problem_id = p.id and p.id = %s and p.org_id = %s
                returning a.id
                """,
                (_uuid(action_id, "Recommended action"), problem_id, org_id),
            )
        else:
            action = _text(_payload().get("action"))
            if not action:
                raise BadRequest("Recommended action is required")
            if action_id is None:
                rows = db.query(
                    """
                    insert into ticket_recommended_actions (problem_id, action)
                    select id, %s from ticket_typical_problems where id = %s and org_id = %s
                    returning id::text, action
                    """,
                    (action, problem_id, org_id),
                )
            else:
                rows = db.query(
                    """
                    update ticket_recommended_actions a set action = %s from ticket_typical_problems p
                    where a.id = %s and a.problem_id = p.id and p.id = %s and p.org_id = %s
                    returning a.id::text, a.action
                    """,
                    (action, _uuid(action_id, "Recommended action"), problem_id, org_id),
                )
        if not rows:
            raise NotFound("Typical problem or recommended action not found")
        if request.method == "DELETE":
            return "", 204
        return {"data": rows[0]}, 201 if action_id is None else 200

    app.register_blueprint(tickets)
