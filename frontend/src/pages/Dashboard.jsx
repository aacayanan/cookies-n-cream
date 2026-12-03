import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  BarChart3,
  Boxes,
  Info,
  LifeBuoy,
  MapPin,
  Package,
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
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { StatusPill } from "@/components/StatusPill";
import TrendChart from "@/components/TrendChart";
import { isAdmin } from "@/lib/auth";
import { changeFrom } from "@/lib/chart";
import { getDashboard } from "@/lib/dashboard-api";
import { formatMoney, formatStatus } from "@/lib/format";
import { cn } from "@/lib/utils";

// Icon resolution lives here so the data module stays plain serializable data.
const KPI_ICONS = {
  "open-orders": ShoppingCart,
  "in-transit": Truck,
  "low-stock": Boxes,
  "open-tickets": LifeBuoy,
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
const CRITICAL_KPI_IDS = new Set(["low-stock", "open-tickets"]);

// `countKey` is a field in the backend's `counts` block; `hint` may read the
// other counts too (the ticket hint reports the urgent subset).
const KPI_DEFS = [
  {
    id: "open-orders",
    label: "Open orders",
    countKey: "open_orders",
    hint: "Pending through ready to ship",
  },
  {
    id: "in-transit",
    label: "Shipments in transit",
    countKey: "in_transit",
    hint: "Including delayed",
  },
  {
    id: "low-stock",
    label: "Low-stock items",
    countKey: "low_stock",
    hint: "At or below reorder level",
  },
  {
    id: "open-tickets",
    label: "Open trouble tickets",
    countKey: "open_tickets",
    hint: (counts) =>
      counts.urgent_open_tickets > 0
        ? `${counts.urgent_open_tickets} urgent`
        : "None urgent",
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

const RANGES = [
  { value: "7d", label: "7 days", days: 7 },
  { value: "30d", label: "30 days", days: 30 },
  { value: "90d", label: "90 days", days: 90 },
];

const METRIC_DEFS = [
  { id: "orders", label: "Orders" },
  { id: "revenue", label: "Revenue" },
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
    <Card size="sm" className="gap-0">
      <CardContent className="flex flex-col gap-4">
        <div className="flex items-start justify-between gap-3">
          <p className="text-sm text-muted-foreground">{label}</p>
          <span className="flex size-8 shrink-0 items-center justify-center rounded-lg border border-border text-muted-foreground">
            <Icon className="size-4" aria-hidden="true" />
          </span>
        </div>
        <div>
          <p
            className={cn(
              "text-3xl leading-none font-semibold tracking-tight",
              alerting && "text-destructive",
            )}
          >
            {value}
          </p>
          <p className="mt-2 text-xs text-muted-foreground">{hint}</p>
        </div>
      </CardContent>
    </Card>
  );
}

function ChangeChip({ change }) {
  return (
    <span
      className={cn(
        "font-medium",
        change.direction === "down" ? "text-destructive" : "text-foreground",
      )}
    >
      {change.label}
    </span>
  );
}

const PAYMENT_LABELS = {
  paid: "Paid",
  partial: "Partial",
  unpaid: "Unpaid",
};

// Payment state is the server's read of amount paid against the order total;
// only a settled order is neutral, anything outstanding is red.
function PaymentPill({ status }) {
  if (!PAYMENT_LABELS[status]) {
    return <span className="text-muted-foreground">—</span>;
  }
  const settled = status === "paid";
  return (
    <span
      className={cn(
        "inline-flex items-center whitespace-nowrap rounded-full border px-2 py-0.5 text-xs font-medium",
        settled
          ? "border-border bg-muted text-muted-foreground"
          : "border-destructive/30 bg-destructive/10 text-destructive",
      )}
    >
      {PAYMENT_LABELS[status]}
    </span>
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
  const [refreshing, setRefreshing] = useState(false);
  const [range, setRange] = useState("30d");
  const [metric, setMetric] = useState("orders");
  const loadedOnce = useRef(false);
  const admin = isAdmin();

  useEffect(() => {
    let ignore = false;
    // A range change keeps the previous frame on screen at reduced opacity
    // instead of flashing the loading state.
    if (loadedOnce.current) setRefreshing(true);
    else setLoading(true);
    getDashboard({ range })
      .then((payload) => {
        if (ignore) return;
        setData(payload);
        setError("");
        loadedOnce.current = true;
      })
      .catch((failure) => {
        if (ignore) return;
        setError(
          failure instanceof Error ? failure.message : "Unable to load dashboard",
        );
      })
      .finally(() => {
        if (ignore) return;
        setLoading(false);
        setRefreshing(false);
      });
    return () => {
      ignore = true;
    };
  }, [range]);

  const counts = data?.counts ?? {};
  const alerts = data ? buildAlerts(counts) : [];
  const actions = QUICK_ACTIONS.filter(
    (action) => !action.adminOnly || admin,
  );
  const trend = data?.trend ?? null;
  const rangeDef = RANGES.find((option) => option.value === range) ?? RANGES[1];
  const totals = trend?.totals ?? { orders: 0, revenue: 0 };
  const previous = trend?.previous ?? { orders: 0, revenue: 0 };

  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
          <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
            A live overview of orders, shipments, inventory, and trouble tickets
            for your organization.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {actions.map((action) => {
            const Icon = ACTION_ICONS[action.icon];
            return (
              <Link
                key={action.id}
                to={action.to}
                className={buttonVariants({ variant: "outline", size: "sm" })}
              >
                <Icon aria-hidden="true" />
                {action.label}
              </Link>
            );
          })}
        </div>
      </div>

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
          {/* KPI tiles: 2 across on mobile, 4 on wide screens */}
          <section
            aria-label="Key metrics"
            className="mt-6 grid grid-cols-2 gap-4 xl:grid-cols-4"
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

          {/* Chart + recent activity | alerts rail */}
          <div className="mt-6 grid gap-6 xl:grid-cols-3">
            <div className="min-w-0 space-y-6 xl:col-span-2">
              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle className="flex items-center gap-2">
                    <BarChart3
                      className="size-4 text-muted-foreground"
                      aria-hidden="true"
                    />
                    Order overview
                  </CardTitle>
                  <CardAction>
                    <div
                      role="group"
                      aria-label="Date range"
                      className="flex rounded-lg border border-border p-0.5"
                    >
                      {RANGES.map((option) => (
                        <button
                          key={option.value}
                          type="button"
                          onClick={() => setRange(option.value)}
                          aria-pressed={range === option.value}
                          className={cn(
                            "rounded-md px-2.5 py-1 text-xs font-medium transition-colors",
                            range === option.value
                              ? "bg-muted text-foreground"
                              : "text-muted-foreground hover:text-foreground",
                          )}
                        >
                          {option.label}
                        </button>
                      ))}
                    </div>
                  </CardAction>
                </CardHeader>
                <CardContent
                  className={cn(refreshing && "opacity-60 transition-opacity")}
                >
                  <div className="flex flex-wrap items-end justify-between gap-4">
                    <div className="flex flex-wrap gap-8">
                      <div>
                        <p className="text-xs text-muted-foreground">
                          Orders created
                        </p>
                        <p className="mt-1 text-2xl font-semibold tracking-tight">
                          {totals.orders}
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          <ChangeChip
                            change={changeFrom(
                              totals.orders,
                              previous.orders,
                            )}
                          />{" "}
                          vs previous {rangeDef.days} days
                        </p>
                      </div>
                      <div>
                        <p className="text-xs text-muted-foreground">
                          Revenue received
                        </p>
                        <p className="mt-1 text-2xl font-semibold tracking-tight">
                          {formatMoney(totals.revenue)}
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          <ChangeChip
                            change={changeFrom(
                              totals.revenue,
                              previous.revenue,
                            )}
                          />{" "}
                          vs previous {rangeDef.days} days
                        </p>
                      </div>
                    </div>
                    <div
                      role="group"
                      aria-label="Chart metric"
                      className="flex rounded-lg border border-border p-0.5"
                    >
                      {METRIC_DEFS.map((option) => (
                        <button
                          key={option.id}
                          type="button"
                          onClick={() => setMetric(option.id)}
                          aria-pressed={metric === option.id}
                          className={cn(
                            "rounded-md px-2.5 py-1 text-xs font-medium transition-colors",
                            metric === option.id
                              ? "bg-muted text-foreground"
                              : "text-muted-foreground hover:text-foreground",
                          )}
                        >
                          {option.label}
                        </button>
                      ))}
                    </div>
                  </div>
                  {trend ? (
                    <div className="mt-4">
                      <TrendChart
                        points={trend.points}
                        metric={metric}
                        rangeLabel={`the last ${rangeDef.days} days`}
                      />
                    </div>
                  ) : (
                    <EmptyRow>No trend data available.</EmptyRow>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle className="flex items-center gap-2">
                    <Receipt
                      className="size-4 text-muted-foreground"
                      aria-hidden="true"
                    />
                    Recent orders
                  </CardTitle>
                  <CardAction>
                    <SectionLink to="/orders">View all orders</SectionLink>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  {data.recent_orders.length === 0 ? (
                    <EmptyRow>No orders yet.</EmptyRow>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full text-sm">
                        <thead>
                          <tr className="border-b border-border text-left text-xs text-muted-foreground">
                            <th className="py-2 pr-4 font-medium">Order</th>
                            <th className="py-2 pr-4 font-medium">Customer</th>
                            <th className="py-2 pr-4 text-right font-medium">
                              Qty
                            </th>
                            <th className="py-2 pr-4 font-medium">Status</th>
                            <th className="py-2 pr-4 font-medium">Payment</th>
                            <th className="py-2 pr-4 text-right font-medium">
                              Total
                            </th>
                            <th className="py-2 text-right font-medium">
                              Placed
                            </th>
                          </tr>
                        </thead>
                        <tbody>
                          {data.recent_orders.map((order) => (
                            <tr
                              key={order.id}
                              className="border-b border-border last:border-0"
                            >
                              <td className="py-3 pr-4 font-medium whitespace-nowrap">
                                <Link
                                  to={`/orders/${order.id}`}
                                  className="underline-offset-4 hover:underline"
                                >
                                  #{order.order_number}
                                </Link>
                              </td>
                              <td className="py-3 pr-4">
                                <span className="block max-w-52 truncate">
                                  {order.customer_name}
                                </span>
                              </td>
                              <td className="py-3 pr-4 text-right whitespace-nowrap tabular-nums">
                                {order.item_quantity ?? 0}
                              </td>
                              <td className="py-3 pr-4">
                                <StatusPill status={order.status} />
                              </td>
                              <td className="py-3 pr-4">
                                <PaymentPill status={order.payment_status} />
                              </td>
                              <td className="py-3 pr-4 text-right whitespace-nowrap tabular-nums">
                                {formatMoney(order.total_amount)}
                              </td>
                              <td className="py-3 text-right whitespace-nowrap text-muted-foreground">
                                <span className="block">
                                  {formatDate(order.created_at)}
                                </span>
                                {order.expected_ship_date && (
                                  <span className="block text-xs">
                                    Ships {formatDate(order.expected_ship_date)}
                                  </span>
                                )}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="border-b border-border pb-4">
                  <CardTitle className="flex items-center gap-2">
                    <Truck
                      className="size-4 text-muted-foreground"
                      aria-hidden="true"
                    />
                    Recent shipments
                  </CardTitle>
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
                  <CardTitle className="flex items-center gap-2">
                    <AlertTriangle
                      className="size-4 text-muted-foreground"
                      aria-hidden="true"
                    />
                    Important alerts
                  </CardTitle>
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
                  <CardTitle className="flex items-center gap-2">
                    <Boxes
                      className="size-4 text-muted-foreground"
                      aria-hidden="true"
                    />
                    Low-stock inventory
                  </CardTitle>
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
                  <CardTitle className="flex items-center gap-2">
                    <LifeBuoy
                      className="size-4 text-muted-foreground"
                      aria-hidden="true"
                    />
                    Open trouble tickets
                  </CardTitle>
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
