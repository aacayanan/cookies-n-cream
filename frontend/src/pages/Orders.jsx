import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, Plus } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { StatusPill } from "@/components/StatusPill";
import { listOrders } from "@/lib/orders-api";
import { formatMoney, formatStatus } from "@/lib/format";

function Orders() {
  const [orders, setOrders] = useState([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let ignore = false;
    listOrders()
      .then((rows) => {
        if (ignore) return;
        setOrders(rows);
        setError("");
      })
      .catch((err) => {
        if (ignore) return;
        setError(
          err instanceof Error ? err.message : "Unable to load orders",
        );
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, []);

  const term = query.trim().toLowerCase();
  const visible = term
    ? orders.filter(
        (order) =>
          String(order.order_number ?? "").includes(term) ||
          (order.customer_name ?? "").toLowerCase().includes(term),
      )
    : orders;

  return (
    <div className="flex flex-col gap-6">
      <header data-print-only className="border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Orders · printed {new Date().toLocaleDateString()}
        </p>
      </header>
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Orders</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Enter orders, reserve stock and record payment dates.
          </p>
        </div>
        <div className="flex items-center gap-2" data-print-hide>
          <ScreenHelp screen="orders" />
          <PrintButton />
          {/* DEC-002: members create and read their own organization's orders. */}
          <Link to="/orders/new" className={buttonVariants()}>
            <Plus />
            New order
          </Link>
        </div>
      </div>

      <Card>
        <CardHeader className="border-b border-border pb-4">
          <CardTitle>Order history</CardTitle>
          <CardDescription>
            Totals are computed by the server from line costs plus shipping.
          </CardDescription>
          <CardAction className="text-sm text-muted-foreground">
            {visible.length} order{visible.length === 1 ? "" : "s"}
          </CardAction>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <Input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search by order number or customer"
            aria-label="Search orders"
          />

          {error && (
            <p className="text-sm font-medium text-destructive" role="alert">
              {error}
            </p>
          )}
          {loading && <p className="text-sm text-muted-foreground">Loading…</p>}
          {!loading && !error && visible.length === 0 && (
            <p className="text-sm text-muted-foreground">
              No orders yet.
            </p>
          )}

          {visible.length > 0 && (
            <ul className="divide-y divide-border border-t border-border">
              {visible.map((order) => (
                <li key={order.id}>
                  <Link
                    to={`/orders/${order.id}`}
                    className="flex items-center justify-between gap-4 py-3 hover:bg-muted/60"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        Order #{order.order_number} · {order.customer_name}
                      </p>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {order.requested_receipt_date
                          ? `Requested ${order.requested_receipt_date}`
                          : "No requested date"}
                        {order.expected_ship_date
                          ? ` · Ships ${order.expected_ship_date}`
                          : ""}
                      </p>
                    </div>
                    <div className="flex items-center gap-4">
                      <div className="text-right">
                        <p className="text-sm font-medium tabular-nums">
                          {formatMoney(order.total_amount)}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {order.payment_received_at
                            ? "Paid"
                            : "Payment due"}
                        </p>
                      </div>
                      <StatusPill status={order.status} />
                      <ChevronRight className="size-4 text-muted-foreground" />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <p className="text-xs text-muted-foreground">
        Order states shown here include derived shipment progress (
        {formatStatus("partially_shipped")}).
      </p>
    </div>
  );
}

export default Orders;
