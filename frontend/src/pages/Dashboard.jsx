import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BarChart3,
  Boxes,
  Info,
  LifeBuoy,
  MapPin,
  Package,
  PackageCheck,
  Plus,
  Receipt,
  ShoppingCart,
  Truck,
  UserPlus,
} from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { StatusPill } from "@/components/StatusPill";
import { isAdmin } from "@/lib/auth";
import { getDashboard } from "@/lib/dashboard-api";
import { formatMoney, formatStatus } from "@/lib/format";
import { cn } from "@/lib/utils";

// Icon resolution lives here so the data module stays plain serializable data.
const KPI_ICONS = {
  "open-orders": ShoppingCart,
  "ready-to-ship": PackageCheck,
  "in-transit": Truck,
  "low-stock": Boxes,
  "open-tickets": LifeBuoy,
  "overdue-invoices": Receipt,
};

const ACTION_ICONS = {
  plus: Plus,
  "user-plus": UserPlus,
  package: Package,
  "map-pin": MapPin,
  "life-buoy": LifeBuoy,
  "bar-chart": BarChart3,
};

// KPI tiles whose value turns red when non-zero.
const CRITICAL_KPI_IDS = new Set(["low-stock", "overdue-invoices"]);

// `countKey` is a field in the backend's `counts` block; `hint` may read the
// other counts too (the ticket hint reports the urgent subset).
const KPI_DEFS = [
  {
    id: "open-orders",
    label: "Open orders",
    countKey: "open_orders",
    hint: "pending through ready to ship",
  },
  {
    id: "ready-to-ship",
    label: "Ready for shipment",
    countKey: "ready_to_ship",
    hint: "packed, awaiting pickup",
  },
  {
    id: "in-transit",
    label: "Shipments in transit",
    countKey: "in_transit",
    hint: "including delayed",
  },
  {
    id: "low-stock",
    label: "Low-stock inventory",
    countKey: "low_stock",
    hint: "at or below reorder level",
  },
  {
    id: "open-tickets",
    label: "Open trouble tickets",
    countKey: "open_tickets",
    hint: (counts) =>
      counts.urgent_open_tickets > 0
        ? `${counts.urgent_open_tickets} urgent`
        : "none urgent",
  },
  {
    id: "overdue-invoices",
    label: "Overdue invoices",
    countKey: "overdue_invoices",
    hint: "past due",
  },
];

// Quick actions are UI-only, so they stay in the component; admin-only ones
// are hidden for members (the backend enforces the role regardless).
const QUICK_ACTIONS = [
  { id: "create-order", label: "Create order", to: "/orders/new", icon: "plus" },
  {
    id: "add-customer",
    label: "Add customer",
    to: "/customers/new",
    icon: "user-plus",
    adminOnly: true,
  },
  {
    id: "view-inventory",
    label: "View inventory",
    to: "/inventory",
    icon: "package",
  },
  {
    id: "track-shipment",
    label: "Track shipment",
    to: "/shipments",
    icon: "map-pin",
  },
  {
    id: "new-ticket",
    label: "Create trouble ticket",
    to: "/trouble-tickets",
    icon: "life-buoy",
  },
  {
    id: "view-reports",
    label: "View reports",
    to: "/reports",
    icon: "bar-chart",
  },
];

function plural(count, singular, pluralForm = `${singular}s`) {
  return `${count} ${count === 1 ? singular : pluralForm}`;
}

// Alerts are derived from the real counts, so they disappear when resolved.
function buildAlerts(counts) {
  const alerts = [];
  if (counts.delayed_shipments > 0) {
    alerts.push({
      id: "delayed-shipments",
      severity: "danger",
      text: `${plural(counts.delayed_shipments, "shipment")} delayed in transit.`,
      to: "/shipments",
    });
  }
  if (counts.low_stock > 0) {
    alerts.push({
      id: "low-stock",
      severity: "danger",
      text: `${plural(counts.low_stock, "inventory item")} at or below reorder level.`,
      to: "/inventory",
    });
  }
  if (counts.urgent_open_tickets > 0) {
    alerts.push({
      id: "urgent-tickets",
      severity: "danger",
      text: `${plural(counts.urgent_open_tickets, "urgent trouble ticket")} open.`,
      to: "/trouble-tickets",
    });
  }
  if (counts.overdue_invoices > 0) {
    alerts.push({
      id: "overdue-invoices",
      severity: "info",
      text: `${plural(counts.overdue_invoices, "invoice")} overdue.`,
      to: "/reports/outstanding-invoices",
    });
  }
  return alerts;
}

function formatDate(value) {
  if (!value) return "—";
  // Date-only strings (ETA, reported dates) are calendar dates, not instants;
  // parse them locally so a negative UTC offset cannot shift them a day back.
  const date = /^\d{4}-\d{2}-\d{2}$/.test(value)
    ? new Date(`${value}T00:00:00`)
    : new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function SectionLink({ to, children }) {
  return (
    <Link
      to={to}
      className="text-sm font-medium text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
    >
      {children}
    </Link>
  );
}

function KpiTile({ id, label, value, hint }) {
  const Icon = KPI_ICONS[id];
  const alerting = CRITICAL_KPI_IDS.has(id) && value > 0;

  return (
    <Card size="sm" className="gap-2">
      <CardHeader>
        <CardDescription>{label}</CardDescription>
        <CardAction>
          <Icon className="size-4 text-muted-foreground" aria-hidden="true" />
        </CardAction>
      </CardHeader>
      <CardContent>
        <div
          className={cn(
            "text-2xl font-semibold tracking-tight tabular-nums",
            alerting && "text-destructive",
          )}
        >
          {value}
        </div>
        <p className="mt-1 text-xs text-muted-foreground">{hint}</p>
      </CardContent>
    </Card>
  );
}

function AlertRow({ severity, text, to }) {
  const Icon = severity === "danger" ? AlertTriangle : Info;
  return (
    <li className="flex gap-3 py-2.5 first:pt-0">
      <Icon
        className={cn(
          "mt-0.5 size-4 shrink-0",
          severity === "danger" ? "text-destructive" : "text-muted-foreground",
        )}
        aria-hidden="true"
      />
      <p className="text-sm">
        {to ? (
          <Link to={to} className="underline-offset-4 hover:underline">
            {text}
          </Link>
        ) : (
          text
        )}
      </p>
    </li>
  );
}

function EmptyRow({ children }) {
  return <p className="py-2 text-sm text-muted-foreground">{children}</p>;
}

function Dashboard() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const admin = isAdmin();

  useEffect(() => {
    let ignore = false;
    getDashboard()
      .then((payload) => {
        if (ignore) return;
        setData(payload);
        setError("");
      })
      .catch((failure) => {
        if (ignore) return;
        setError(
          failure instanceof Error ? failure.message : "Unable to load dashboard",
        );
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, []);

  const counts = data?.counts ?? {};
  const alerts = data ? buildAlerts(counts) : [];
  const actions = QUICK_ACTIONS.filter(
    (action) => !action.adminOnly || admin,
  );

  return (
    <div>
      <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
      <p className="mt-2 text-sm text-muted-foreground">
        A live overview of orders, shipments, inventory, and trouble tickets for
        your organization.
      </p>

      {error && (
        <p className="mt-4 text-sm font-medium text-destructive" role="alert">
          {error}
        </p>
      )}
      {loading && !error && (
        <p className="mt-6 text-sm text-muted-foreground">Loading dashboard…</p>
      )}

      {data && (
        <>
          {/* KPI tiles: 2 across on mobile → 3 → 6 on wide screens */}
          <section
            aria-label="Key metrics"
            className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-3 xl:grid-cols-6"
          >
            {KPI_DEFS.map(({ countKey, hint, ...kpi }) => {
              const value = counts[countKey] ?? 0;
              return (
                <KpiTile
                  key={kpi.id}
                  {...kpi}
                  value={value}
                  hint={typeof hint === "function" ? hint(counts) : hint}
                />
              );
            })}
          </section>

          {/* Two columns: quick actions + recent activity | alerts rail */}
          <div className="mt-6 grid gap-6 xl:grid-cols-3">
            <div className="min-w-0 space-y-6 xl:col-span-2">
              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle>Quick actions</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {actions.map((action) => {
                      const Icon = ACTION_ICONS[action.icon];
                      return (
                        <Link
                          key={action.id}
                          to={action.to}
                          className={cn(
                            buttonVariants({ variant: "outline" }),
                            "w-full justify-start gap-2",
                          )}
                        >
                          <Icon aria-hidden="true" />
                          {action.label}
                        </Link>
                      );
                    })}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle>Recent orders</CardTitle>
                  <CardAction>
                    <SectionLink to="/orders">View all</SectionLink>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  {data.recent_orders.length === 0 ? (
                    <EmptyRow>No orders yet.</EmptyRow>
                  ) : (
                    <ul className="divide-y divide-border">
                      {data.recent_orders.map((order) => (
                        <li
                          key={order.id}
                          className="flex items-center justify-between gap-3 py-2.5 first:pt-0"
                        >
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium">
                              #{order.order_number}
                            </p>
                            <p className="truncate text-xs text-muted-foreground">
                              {order.customer_name}
                            </p>
                          </div>
                          <div className="flex shrink-0 items-center gap-3">
                            <span className="text-sm tabular-nums">
                              {formatMoney(order.total_amount)}
                            </span>
                            <StatusPill status={order.status} />
                            <span className="text-xs whitespace-nowrap text-muted-foreground">
                              {formatDate(order.created_at)}
                            </span>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle>Recent shipments</CardTitle>
                  <CardAction>
                    <SectionLink to="/shipments">View all</SectionLink>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  {data.recent_shipments.length === 0 ? (
                    <EmptyRow>No shipments yet.</EmptyRow>
                  ) : (
                    <ul className="divide-y divide-border">
                      {data.recent_shipments.map((shipment) => (
                        <li
                          key={shipment.id}
                          className="flex items-center justify-between gap-3 py-2.5 first:pt-0"
                        >
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium tabular-nums">
                              {shipment.tracking_number ?? "—"}
                            </p>
                            <p className="truncate text-xs text-muted-foreground">
                              {shipment.carrier ?? "—"}
                            </p>
                          </div>
                          <div className="flex shrink-0 items-center gap-3">
                            <StatusPill status={shipment.status} />
                            <span className="text-xs whitespace-nowrap text-muted-foreground">
                              {shipment.eta
                                ? shipment.delivered
                                  ? `Delivered ${formatDate(shipment.eta)}`
                                  : `ETA ${formatDate(shipment.eta)}`
                                : "No ETA"}
                            </span>
                          </div>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>
            </div>

            <aside
              aria-label="Alerts and follow-ups"
              className="min-w-0 space-y-6"
            >
              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle>Important alerts</CardTitle>
                </CardHeader>
                <CardContent>
                  {alerts.length === 0 ? (
                    <EmptyRow>Nothing needs attention right now.</EmptyRow>
                  ) : (
                    <ul className="divide-y divide-border">
                      {alerts.map((alert) => (
                        <AlertRow key={alert.id} {...alert} />
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle>Low-stock inventory</CardTitle>
                  <CardAction>
                    <SectionLink to="/inventory">View all</SectionLink>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  {data.low_stock.length === 0 ? (
                    <EmptyRow>No items at or below reorder level.</EmptyRow>
                  ) : (
                    <ul className="divide-y divide-border">
                      {data.low_stock.map((item) => (
                        <li
                          key={item.id}
                          className="flex items-center justify-between gap-3 py-2.5 first:pt-0"
                        >
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium">
                              {item.name}
                            </p>
                            <p className="truncate text-xs text-muted-foreground">
                              {item.sku}
                            </p>
                          </div>
                          <span className="shrink-0 text-sm font-medium tabular-nums text-destructive">
                            {item.quantity_available} / {item.reorder_level}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle>Open trouble tickets</CardTitle>
                  <CardAction>
                    <SectionLink to="/trouble-tickets">View all</SectionLink>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  {data.open_tickets.length === 0 ? (
                    <EmptyRow>No open trouble tickets.</EmptyRow>
                  ) : (
                    <ul className="divide-y divide-border">
                      {data.open_tickets.map((ticket) => (
                        <li
                          key={ticket.id}
                          className="flex items-start justify-between gap-3 py-2.5 first:pt-0"
                        >
                          <div className="min-w-0">
                            <p className="truncate text-sm font-medium">
                              {ticket.title}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              #{ticket.ticket_number} ·{" "}
                              {formatStatus(ticket.status)}
                            </p>
                          </div>
                          <StatusPill status={ticket.priority} />
                        </li>
                      ))}
                    </ul>
                  )}
                </CardContent>
              </Card>
            </aside>
          </div>
        </>
      )}
    </div>
  );
}

export default Dashboard;
