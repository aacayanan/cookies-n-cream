import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Plus, Trash2 } from "lucide-react";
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
import ScreenHelp from "@/components/ScreenHelp";
import { useOrderLimits } from "@/lib/validation-settings-api";
import { listCustomers } from "@/lib/customers-api";
import { formatMoney, formatStatus } from "@/lib/format";
import {
  formatOrderLimitHelp,
  checkAvailability,
  createOrder,
  emptyOrderForm,
  listInventory,
  orderLimitFor,
  requestShortageTicket,
  validateOrderForm,
} from "@/lib/orders-api";
import { cn } from "@/lib/utils";

// Must match the Input component's styling so <select>s blend into the form.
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

function inventoryLabel(item) {
  const parts = [item.flavor_name, item.container_size_name].filter(Boolean);
  return parts.length ? `${item.name} · ${parts.join(" / ")}` : item.name;
}

function AddressLines({ address }) {
  if (!address) return <span className="text-muted-foreground">Not set</span>;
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

function OrderNew() {
  const navigate = useNavigate();
  const [form, setForm] = useState(emptyOrderForm);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [customers, setCustomers] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [availability, setAvailability] = useState([]);
  const [checking, setChecking] = useState(false);
  const [ticket, setTicket] = useState(null);
  const [requestingTicket, setRequestingTicket] = useState(false);

  useEffect(() => {
    let ignore = false;
    Promise.all([listCustomers(), listInventory()])
      .then(([customerRows, inventoryRows]) => {
        if (ignore) return;
        setCustomers(customerRows);
        setInventory(inventoryRows);
      })
      .catch(() => {
        if (!ignore) setMessage("Unable to load customers or inventory.");
      });
    return () => {
      ignore = true;
    };
  }, []);

  const inventoryById = useMemo(() => {
    const map = {};
    for (const item of inventory) map[item.id] = item;
    return map;
  }, [inventory]);

  const customer = customers.find((row) => row.id === form.customer_id) ?? null;

  const subtotal = useMemo(
    () =>
      form.lines.reduce((sum, line) => {
        const item = inventoryById[line.inventory_item_id];
        const quantity = Number(line.quantity) || 0;
        return sum + (item ? Number(item.unit_price) * quantity : 0);
      }, 0),
    [form.lines, inventoryById],
  );

  // GEN-011: the org's limits; the server enforces the same values.
  const limits = useOrderLimits();
  const limit = customer ? orderLimitFor(customer.status, limits) : null;
  const overLimit = limit !== null && subtotal > limit;

  // ORD-008/009: check stock as the lines change. A shortage shows the
  // available quantity and the expected replenishment date.
  useEffect(() => {
    const lines = form.lines.filter((line) => line.inventory_item_id);
    let ignore = false;
    const timer = setTimeout(() => {
      if (ignore) return;
      if (!lines.length) {
        setAvailability([]);
        return;
      }
      setChecking(true);
      checkAvailability(lines, form.customer_id)
        .then((rows) => {
          if (!ignore) setAvailability(rows);
        })
        .catch(() => {
          if (!ignore) setAvailability([]);
        })
        .finally(() => {
          if (!ignore) setChecking(false);
        });
    }, 300);
    return () => {
      ignore = true;
      clearTimeout(timer);
    };
  }, [form.lines, form.customer_id]);

  const shortages = availability.filter((line) => !line.sufficient);
  const availabilityById = useMemo(() => {
    const map = {};
    for (const line of availability) map[line.inventory_item_id] = line;
    return map;
  }, [availability]);

  function update(field) {
    return (event) => {
      if (field === "customer_id") setTicket(null);
      const value = event.target.value;
      setForm((prev) => ({ ...prev, [field]: value }));
      setErrors((prev) => (prev[field] ? { ...prev, [field]: undefined } : prev));
    };
  }

  function updateLine(index, field) {
    return (event) => {
      setTicket(null);
      const value = event.target.value;
      setForm((prev) => ({
        ...prev,
        lines: prev.lines.map((line, i) =>
          i === index ? { ...line, [field]: value } : line,
        ),
      }));
      setErrors((prev) =>
        prev[`line_${index}`] ? { ...prev, [`line_${index}`]: undefined } : prev,
      );
    };
  }

  function addLine() {
    setTicket(null);
    setForm((prev) => ({
      ...prev,
      lines: [...prev.lines, { inventory_item_id: "", quantity: 1 }],
    }));
  }

  function removeLine(index) {
    setTicket(null);
    setForm((prev) => ({
      ...prev,
      lines: prev.lines.filter((_line, i) => i !== index),
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const nextErrors = validateOrderForm(form);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    setMessage("");
    setTicket(null);
    setIsSubmitting(true);
    try {
      const created = await createOrder(form);
      navigate(created?.id ? `/orders/${created.id}` : "/orders");
    } catch (error) {
      if (error?.status === 409 && error?.body?.shortage) {
        setAvailability(
          error.body.shortage.map((line) => ({ ...line, sufficient: false })),
        );
      }
      setMessage(
        error instanceof Error ? error.message : "Unable to create the order",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleTicket() {
    setMessage("");
    setRequestingTicket(true);
    try {
      const created = await requestShortageTicket({
        customer_id: form.customer_id,
        lines: form.lines,
      });
      setTicket(created);
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to create the ticket",
      );
    } finally {
      setRequestingTicket(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <Link
          to="/orders"
          className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" />
          Back to orders
        </Link>
        <div className="mt-2 flex items-center justify-between gap-4">
          <h1 className="text-2xl font-semibold tracking-tight">New order</h1>
          <ScreenHelp screen="order-new" />
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          {formatOrderLimitHelp(limits)}
        </p>
      </div>

      <form onSubmit={handleSubmit} noValidate className="flex flex-col gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Customer and dates</CardTitle>
            <CardDescription>
              The customer must have a complete shipping address before an
              order can be taken.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-2">
            <Field
              id="customer_id"
              label="Customer"
              error={errors.customer_id}
            >
              <select
                id="customer_id"
                className={fieldClasses}
                value={form.customer_id}
                onChange={update("customer_id")}
              >
                <option value="">Choose a customer</option>
                {customers.map((row) => (
                  <option key={row.id} value={row.id}>
                    {row.name} ({formatStatus(row.status)})
                  </option>
                ))}
              </select>
            </Field>
            <Field id="requested_shipping_type" label="Requested shipping type">
              <Input
                id="requested_shipping_type"
                value={form.requested_shipping_type}
                onChange={update("requested_shipping_type")}
                placeholder="e.g. frozen"
              />
            </Field>
            <Field
              id="requested_receipt_date"
              label="Desired receipt date"
              error={errors.requested_receipt_date}
            >
              <Input
                id="requested_receipt_date"
                type="date"
                value={form.requested_receipt_date}
                onChange={update("requested_receipt_date")}
              />
            </Field>
            <Field
              id="expected_ship_date"
              label="Expected ship date"
              error={errors.expected_ship_date}
            >
              <Input
                id="expected_ship_date"
                type="date"
                value={form.expected_ship_date}
                onChange={update("expected_ship_date")}
              />
            </Field>
            {customer && (
              <div className="grid gap-4 rounded-lg border border-border p-3 text-sm sm:col-span-2 sm:grid-cols-2">
                <div>
                  <p className="text-xs text-muted-foreground">
                    Delivery address
                  </p>
                  <AddressLines address={customer.shipping_address} />
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">
                    Billing address
                  </p>
                  <AddressLines address={customer.billing_address} />
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Order lines</CardTitle>
            <CardDescription>
              Each line is one inventory item (flavor and container size) and a
              quantity. Prices come from the inventory record.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {form.lines.map((line, index) => {
              const item = inventoryById[line.inventory_item_id];
              const stock = availabilityById[line.inventory_item_id];
              return (
                <div
                  key={index}
                  className="flex flex-col gap-2 rounded-lg border border-border p-3"
                >
                  <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_7rem_8rem_auto] sm:items-end">
                    <div className="min-w-0">
                      <Field
                        id={`line_item_${index}`}
                        label="Item"
                        error={errors[`line_${index}`]}
                      >
                        <select
                          id={`line_item_${index}`}
                          className={fieldClasses}
                          value={line.inventory_item_id}
                          onChange={updateLine(index, "inventory_item_id")}
                        >
                          <option value="">Choose an item</option>
                          {inventory.map((row) => (
                            <option key={row.id} value={row.id}>
                              {inventoryLabel(row)}
                            </option>
                          ))}
                        </select>
                      </Field>
                    </div>
                    <div>
                      <Field id={`line_qty_${index}`} label="Quantity">
                        <Input
                          id={`line_qty_${index}`}
                          type="number"
                          min="1"
                          value={line.quantity}
                          onChange={updateLine(index, "quantity")}
                        />
                      </Field>
                    </div>
                    <div>
                      <p className="text-xs text-muted-foreground">Line cost</p>
                      <p className="flex h-8 items-center text-sm font-medium tabular-nums">
                        {formatMoney(
                          (item ? Number(item.unit_price) : 0) *
                            (Number(line.quantity) || 0),
                        )}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="ghost"
                      size="icon-sm"
                      onClick={() => removeLine(index)}
                      disabled={form.lines.length === 1}
                      aria-label="Remove line"
                    >
                      <Trash2 />
                    </Button>
                  </div>
                  {stock && (
                    <p
                      className={cn(
                        "text-xs",
                        stock.sufficient
                          ? "text-muted-foreground"
                          : "text-destructive",
                      )}
                    >
                      {stock.sufficient
                        ? `${stock.available_quantity} available`
                        : `Only ${stock.available_quantity} available` +
                          (stock.expected_date
                            ? `; next ${stock.expected_date}`
                            : "")}
                    </p>
                  )}
                </div>
              );
            })}
            <div>
              <Button type="button" variant="outline" size="sm" onClick={addLine}>
                <Plus />
                Add a line
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Notes</CardTitle>
          </CardHeader>
          <CardContent>
            <textarea
              className={cn(fieldClasses, "h-auto resize-y py-2")}
              rows={3}
              value={form.notes}
              onChange={update("notes")}
              placeholder="Anything the warehouse should know"
            />
          </CardContent>
          <CardFooter className="flex flex-col items-stretch gap-3">
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Subtotal</span>
              <span className="font-medium tabular-nums">
                {formatMoney(subtotal)}
              </span>
            </div>
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">
                Shipping (incurred at shipment)
              </span>
              <span className="font-medium tabular-nums">{formatMoney(0)}</span>
            </div>
            <div className="flex items-center justify-between border-t border-border pt-3 text-sm">
              <span className="font-medium">Order total</span>
              <span className="font-semibold tabular-nums">
                {formatMoney(subtotal)}
              </span>
            </div>
            {overLimit && (
              <p className="text-sm font-medium text-destructive" role="alert">
                This {formatStatus(customer.status)} customer is limited to{" "}
                {formatMoney(limit)} per order.
              </p>
            )}
            {shortages.length > 0 && (
              <div
                className="rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-sm"
                role="alert"
              >
                <p className="font-medium text-destructive">
                  Not enough stock for this order.
                </p>
                <ul className="mt-1 list-disc pl-5 text-destructive">
                  {shortages.map((line) => {
                    const item = inventoryById[line.inventory_item_id];
                    return (
                      <li key={line.inventory_item_id}>
                        {item ? inventoryLabel(item) : line.inventory_item_id}:{" "}
                        {line.available_quantity} available
                        {line.expected_date
                          ? `, expected ${line.expected_date}`
                          : ""}
                      </li>
                    );
                  })}
                </ul>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="mt-3"
                  onClick={handleTicket}
                  disabled={requestingTicket || Boolean(ticket)}
                >
                  {requestingTicket ? "Requesting…" : "Request a trouble ticket"}
                </Button>
                {ticket && (
                  <p className="mt-2 text-xs" role="status">
                    <Link className="font-medium underline" to={`/trouble-tickets?ticket=${ticket.id}`}>View ticket #{ticket.ticket_number}</Link>
                  </p>
                )}
              </div>
            )}
            {checking && (
              <p className="text-xs text-muted-foreground">Checking stock…</p>
            )}
            {message && (
              <p className="text-sm font-medium text-destructive" role="alert">
                {message}
              </p>
            )}
          </CardFooter>
        </Card>

        <div className="flex items-center gap-3">
          <Button type="submit" disabled={isSubmitting || overLimit}>
            {isSubmitting ? "Creating…" : "Create order"}
          </Button>
          <Link to="/orders" className={buttonVariants({ variant: "ghost" })}>
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}

export default OrderNew;
