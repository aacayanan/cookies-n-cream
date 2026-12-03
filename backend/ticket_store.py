"""Shared persistence for manual tickets and module-generated reports."""

from datetime import date, datetime, timezone

from psycopg.types.json import Jsonb


STATUSES = ("open", "in_progress", "closed")
PRIORITIES = ("low", "medium", "high", "urgent")

TICKET_SELECT = """
    select t.*, coalesce(c.name, case when t.reporter_kind = 'customer'
                                       then t.reporter_name end) as customer_name,
           o.order_number, s.tracking_number,
           (select l.id from shipment_loss_damage l where l.ticket_id = t.id
            order by l.reported_at, l.id limit 1) as shipment_incident_id,
           m.inventory_item_id
      from trouble_tickets t
      left join customers c on c.id = t.customer_id and c.org_id = t.org_id
      left join orders o on o.id = t.order_id and o.org_id = t.org_id
      left join shipments s on s.id = t.shipment_id and s.org_id = t.org_id
      left join inventory_movements m on m.id = t.inventory_movement_id
"""


def insert_ticket(
    cur, user, *, title, description, problem_type, reporter_name=None,
    reporter_kind="internal", customer_id=None, priority="medium",
    reported_on=None, detected_on=None, typical_problem_id=None,
    source_module="manual", order_id=None, shipment_id=None, shortage_lines=None,
):
    cur.execute(
        """
        insert into trouble_tickets (
            org_id, created_by, title, description, problem_type, reporter_kind,
            reporter_name, customer_id, priority, reported_on, detected_on,
            typical_problem_id, source_module, order_id, shipment_id, shortage_lines
        ) values (
            %s, %s, %s, %s, %s, %s,
            coalesce(%s, (select nullif(btrim(full_name), '') from profiles where id = %s), %s),
            %s, %s, coalesce(%s, (now() at time zone 'UTC')::date), %s,
            %s, %s, %s, %s, %s
        )
        returning id, ticket_number
        """,
        (
            user["org_id"], user["id"], title, description, problem_type, reporter_kind,
            reporter_name, user["id"], user["email"], customer_id, priority, reported_on,
            detected_on, typical_problem_id, source_module, order_id, shipment_id,
            Jsonb(shortage_lines) if shortage_lines else None,
        ),
    )
    return cur.fetchone()


def serialize(row):
    ticket = {}
    for key, value in row.items():
        if key.endswith("_id") or key in ("id", "created_by", "assigned_to"):
            ticket[key] = str(value) if value is not None else None
        elif isinstance(value, datetime):
            ticket[key] = value.astimezone(timezone.utc).isoformat()
        elif isinstance(value, date):
            ticket[key] = value.isoformat()
        else:
            ticket[key] = value
    if ticket["status"] == "resolved":
        ticket["status"] = "closed"
    return ticket


def utc_date(value):
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.astimezone(timezone.utc).date() if value is not None else None
