import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import FormField from "@/components/FormField";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { StatusPill } from "@/components/StatusPill";
import { isAdmin } from "@/lib/auth";
import { formatMoney, formatStatus } from "@/lib/format";
import {
  cancelOrder,
  getOrder,
  orderToForm,
  recordPayment,
  updateOrderMetadata,
} from "@/lib/orders-api";
import { cn } from "@/lib/utils";

const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

// Field help (GEN-021/022) comes from the shared FormField. The help key is
// "order.<field>", with any line index dropped: line_item_0 -> order.line_item.
function Field({ id, label, error, children }) {
  return (
    <FormField
      id={id}
      label={label}
      error={error}
      helpKey={`order.${id.replace(/_\d+$/, "")}`}
    >
      {children}
    </FormField>
  );
}

function DetailRow({ label, children }) {
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-sm">{children}</dd>
    </div>
  );
}

function AddressBlock({ address }) {
  if (!address) return <span className="text-muted-foreground">—</span>;
  const lines = [
    address.address_line_1,
    address.address_line_2,
    [address.city, address.state, address.postal_code]
      .filter(Boolean)
      .join(", "),
  ].filter(Boolean);
  return (
    <span>
      {lines.map((line) => (
        <span key={line} className="block">
          {line}
        </span>
      ))}
    </span>
  );
}

function displayDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleDateString();
}

function OrderDetail() {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [status, setStatus] = useState("loading");
  const [isEditing, setIsEditing] = useState(false);
  const [form, setForm] = useState(orderToForm(null));
  const [payment, setPayment] = useState({ received_on: "", amount: "" });
  const [message, setMessage] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [prevId, setPrevId] = useState(id);

  // Reset the page when navigating between orders — adjust state during
  // render (React's recommended pattern; setState-in-effect is banned).
  if (prevId !== id) {
    setPrevId(id);
    setOrder(null);
    setStatus("loading");
    setIsEditing(false);
    setMessage("");
    setNotice("");
  }

  async function load() {
    setStatus("loading");
    try {
      const row = await getOrder(id);
      if (!row) {
        setStatus("notfound");
        return;
      }
      setOrder(row);
      setForm(orderToForm(row));
      setStatus("ready");
    } catch (error) {
      if (error?.status === 404) {
        setStatus("notfound");
        return;
      }
      setMessage(
        error instanceof Error ? error.message : "Unable to load the order",
      );
      setStatus("error");
    }
  }

  useEffect(() => {
    let ignore = false;
    getOrder(id)
      .then((row) => {
        if (ignore) return;
        if (!row) {
          setStatus("notfound");
          return;
        }
        setOrder(row);
        setForm(orderToForm(row));
        setStatus("ready");
      })
      .catch((error) => {
        if (ignore) return;
        if (error?.status === 404) {
          setStatus("notfound");
          return;
        }
        setMessage(
          error instanceof Error ? error.message : "Unable to load the order",
        );
        setStatus("error");
      });
    return () => {
      ignore = true;
    };
  }, [id]);

  function update(field) {
    return (event) =>
      setForm((prev) => ({ ...prev, [field]: event.target.value }));
  }

  async function handleSave(event) {
    event.preventDefault();
    setMessage("");
    setNotice("");
    setBusy(true);
    try {
      await updateOrderMetadata(id, form);
      setNotice("Order updated.");
      setIsEditing(false);
      await load();
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to update the order",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleCancel() {
    if (!window.confirm("Cancel this order? Reservations will be released.")) {
      return;
    }
    setMessage("");
    setNotice("");
    setBusy(true);
    try {
      await cancelOrder(id);
      setNotice("Order cancelled.");
      await load();
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to cancel the order",
      );
    } finally {
      setBusy(false);
    }
  }

  async function handlePayment(event) {
    event.preventDefault();
    setMessage("");
    setNotice("");
    setBusy(true);
    try {
      await recordPayment(id, payment);
      setPayment({ received_on: "", amount: "" });
      setNotice("Payment recorded.");
      await load();
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to record the payment",
      );
    } finally {
      setBusy(false);
    }
  }

  if (status === "loading") {
    return <p className="text-sm text-muted-foreground">Loading…</p>;
  }
  if (status === "notfound") {
    return (
      <div className="flex flex-col gap-3">
        <p className="text-sm text-muted-foreground">Order not found.</p>
        <Link to="/orders" className={buttonVariants({ variant: "outline" })}>
          Back to orders
        </Link>
      </div>
    );
  }
  if (status === "error" || !order) {
    return (
      <p className="text-sm font-medium text-destructive" role="alert">
        {message || "Unable to load the order."}
      </p>
    );
  }

  const admin = isAdmin();
  const cancellable = admin && order.status !== "cancelled";

  return (
    <div className="flex flex-col gap-6">
      <header data-print-only className="border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Order #{order.order_number} · {order.customer_name} · printed{" "}
          {new Date().toLocaleDateString()}
        </p>
      </header>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <Link
            to="/orders"
            data-print-hide
            className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="size-4" />
            Back to orders
          </Link>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight">
            Order #{order.order_number}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {order.customer_name}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusPill status={order.status} />
          <div className="flex items-center gap-3" data-print-hide>
            <ScreenHelp screen="order-detail" />
            {!isEditing && <PrintButton />}
          </div>
          {admin && order.status !== "cancelled" && (
            <Button
              variant="outline"
              size="sm"
              data-print-hide
              onClick={() => setIsEditing((value) => !value)}
            >
              {isEditing ? "Stop editing" : "Edit details"}
            </Button>
          )}
          {cancellable && (
            <Button
              variant="destructive"
              size="sm"
              data-print-hide
              onClick={handleCancel}
              disabled={busy}
            >
              Cancel order
            </Button>
          )}
        </div>
      </div>

      {notice && (
        <p className="text-sm font-medium text-emerald-600" role="status">
          {notice}
        </p>
      )}
      {message && (
        <p className="text-sm font-medium text-destructive" role="alert">
          {message}
        </p>
      )}

      {isEditing ? (
        <Card>
          <CardHeader>
            <CardTitle>Edit order details</CardTitle>
            <CardDescription>
              Lines cannot change after part of the order has shipped.
            </CardDescription>
          </CardHeader>
          <form onSubmit={handleSave}>
            <CardContent className="grid gap-4 sm:grid-cols-2">
              <Field id="requested_shipping_type" label="Requested shipping type">
                <Input
                  id="requested_shipping_type"
                  value={form.requested_shipping_type}
                  onChange={update("requested_shipping_type")}
                />
              </Field>
              <Field id="requested_receipt_date" label="Desired receipt date">
                <Input
                  id="requested_receipt_date"
                  type="date"
                  value={form.requested_receipt_date}
                  onChange={update("requested_receipt_date")}
                />
              </Field>
              <Field id="expected_ship_date" label="Expected ship date">
                <Input
                  id="expected_ship_date"
                  type="date"
                  value={form.expected_ship_date}
                  onChange={update("expected_ship_date")}
                />
              </Field>
              <div className="sm:col-span-2">
                <Field id="notes" label="Notes">
                  <textarea
                    id="notes"
                    className={cn(fieldClasses, "h-auto resize-y py-2")}
                    rows={3}
                    value={form.notes}
                    onChange={update("notes")}
                  />
                </Field>
              </div>
            </CardContent>
            <CardFooter className="gap-3">
              <Button type="submit" disabled={busy}>
                {busy ? "Saving…" : "Save changes"}
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={() => {
                  setForm(orderToForm(order));
                  setIsEditing(false);
                }}
              >
                Cancel
              </Button>
            </CardFooter>
          </form>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Order summary</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
              <dl className="grid gap-4 sm:grid-cols-2">
                <DetailRow label="Customer">
                  {order.customer_name} ({formatStatus(order.customer.status)})
                </DetailRow>
                <DetailRow label="Requested shipping type">
                  {order.requested_shipping_type || "—"}
                </DetailRow>
                <DetailRow label="Desired receipt date">
                  {displayDate(order.requested_receipt_date)}
                </DetailRow>
                <DetailRow label="Expected ship date">
                  {displayDate(order.expected_ship_date)}
                </DetailRow>
                <DetailRow label="Shipping address">
                  <AddressBlock address={order.shipping_address} />
                </DetailRow>
                <DetailRow label="Billing address">
                  <AddressBlock address={order.billing_address} />
                </DetailRow>
              </dl>

              <div>
                <h3 className="text-sm font-medium">Lines</h3>
                <ul className="mt-2 divide-y divide-border border-t border-border">
                  {order.order_items.map((line) => (
                    <li
                      key={line.id}
                      className="flex items-center justify-between gap-3 py-2 text-sm"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium">
                          {line.inventory.name}
                        </p>
                        <p className="text-xs text-muted-foreground">
                          {line.quantity} × {formatMoney(line.unit_price)} ·{" "}
                          {line.fulfillment_state}
                          {line.shipped_quantity
                            ? ` (${line.shipped_quantity} shipped)`
                            : ""}
                        </p>
                      </div>
                      <span className="tabular-nums">
                        {formatMoney(line.line_total)}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>

              {order.notes && (
                <DetailRow label="Notes">{order.notes}</DetailRow>
              )}
            </CardContent>
            <CardFooter className="flex flex-col gap-2">
              <div className="flex w-full items-center justify-between text-sm">
                <span className="text-muted-foreground">Subtotal</span>
                <span className="tabular-nums">
                  {formatMoney(order.subtotal_amount)}
                </span>
              </div>
              <div className="flex w-full items-center justify-between text-sm">
                <span className="text-muted-foreground">Shipping</span>
                <span className="tabular-nums">
                  {formatMoney(order.shipping_cost)}
                </span>
              </div>
              <div className="flex w-full items-center justify-between border-t border-border pt-2 text-sm font-semibold">
                <span>Total</span>
                <span className="tabular-nums">
                  {formatMoney(order.total_amount)}
                </span>
              </div>
            </CardFooter>
          </Card>

          <div className="flex flex-col gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Payments</CardTitle>
                <CardDescription>ORD-015 payment dates.</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-col gap-2">
                {order.payments.length === 0 && (
                  <p className="text-sm text-muted-foreground">
                    No payments recorded.
                  </p>
                )}
                {order.payments.map((entry) => (
                  <div
                    key={`${entry.received_on}-${entry.amount}`}
                    className="flex items-center justify-between text-sm"
                  >
                    <span>{displayDate(entry.received_on)}</span>
                    <span className="tabular-nums">
                      {formatMoney(entry.amount)}
                    </span>
                  </div>
                ))}
                {admin && (
                  <form
                    data-print-hide
                    onSubmit={handlePayment}
                    className="mt-3 flex flex-col gap-2 border-t border-border pt-3"
                  >
                    <Field id="received_on" label="Payment date">
                      <Input
                        id="received_on"
                        type="date"
                        value={payment.received_on}
                        onChange={(event) =>
                          setPayment((prev) => ({
                            ...prev,
                            received_on: event.target.value,
                          }))
                        }
                        required
                      />
                    </Field>
                    <Field id="amount" label="Amount">
                      <Input
                        id="amount"
                        type="number"
                        min="0"
                        step="0.01"
                        value={payment.amount}
                        onChange={(event) =>
                          setPayment((prev) => ({
                            ...prev,
                            amount: event.target.value,
                          }))
                        }
                        required
                      />
                    </Field>
                    <Button type="submit" size="sm" disabled={busy}>
                      Record payment
                    </Button>
                  </form>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Shipments</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-2 text-sm">
                {order.shipment_destinations.length === 0 && (
                  <p className="text-muted-foreground">No shipments yet.</p>
                )}
                {order.shipment_destinations.map((shipment) => (
                  <Link
                    key={shipment.shipment_id}
                    to={`/shipments/${shipment.shipment_id}`}
                    className="flex items-center justify-between gap-2 rounded-lg border border-border px-3 py-2 hover:bg-muted/60"
                  >
                    <span>
                      {shipment.destination_city || "Shipment"}
                    </span>
                    <StatusPill status={shipment.status} />
                  </Link>
                ))}
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}

export default OrderDetail;
