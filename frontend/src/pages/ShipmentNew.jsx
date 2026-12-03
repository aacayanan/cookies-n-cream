import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowLeft, Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  createShipment,
  emptyShipmentForm,
  listOrders,
  validateShipmentForm,
} from "@/lib/shipments-api";
import { getShippingOptions } from "@/lib/shipping-catalog-api";

// Matches the Input component's styling so the selects blend in.
const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function ShipmentNew() {
  const navigate = useNavigate();
  const [form, setForm] = useState(emptyShipmentForm());
  const [orders, setOrders] = useState([]);
  const [optionsByCustomer, setOptionsByCustomer] = useState({});
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    listOrders().then(setOrders).catch(() => setOrders([]));
  }, []);

  const order = useMemo(
    () => orders.find((candidate) => candidate.id === form.order_id) ?? null,
    [orders, form.order_id],
  );

  // The shipping options follow the destination region: the customer's
  // shipping address decides it (SHP-004/005). They are keyed by customer so
  // that switching orders shows that order's options, with no stale rows.
  useEffect(() => {
    if (!order) return;
    let ignore = false;
    getShippingOptions({ customer_id: order.customer_id })
      .then((result) => {
        if (ignore) return;
        setOptionsByCustomer((current) => ({
          ...current,
          [order.customer_id]: result.options,
        }));
      })
      .catch(() => {
        if (ignore) return;
        setOptionsByCustomer((current) => ({
          ...current,
          [order.customer_id]: [],
        }));
      });
    return () => {
      ignore = true;
    };
  }, [order]);

  const options = order ? optionsByCustomer[order.customer_id] ?? [] : [];

  function update(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function updateBox(index, key, value) {
    setForm((current) => ({
      ...current,
      boxes: current.boxes.map((box, boxIndex) =>
        boxIndex === index ? { ...box, [key]: value } : box,
      ),
    }));
  }

  function updateItem(boxIndex, itemIndex, key, value) {
    setForm((current) => ({
      ...current,
      boxes: current.boxes.map((box, index) =>
        index !== boxIndex
          ? box
          : {
              ...box,
              items: box.items.map((item, i) =>
                i === itemIndex ? { ...item, [key]: value } : item,
              ),
            },
      ),
    }));
  }

  function addBox() {
    setForm((current) => ({
      ...current,
      boxes: [
        ...current.boxes,
        {
          shipping_method_id: "",
          shipping_vendor_id: "",
          notes: "",
          items: [{ order_item_id: "", quantity: 1 }],
        },
      ],
    }));
  }

  function removeBox(index) {
    setForm((current) => ({
      ...current,
      boxes: current.boxes.filter((_, boxIndex) => boxIndex !== index),
    }));
  }

  function addItem(boxIndex) {
    setForm((current) => ({
      ...current,
      boxes: current.boxes.map((box, index) =>
        index !== boxIndex
          ? box
          : { ...box, items: [...box.items, { order_item_id: "", quantity: 1 }] },
      ),
    }));
  }

  function removeItem(boxIndex, itemIndex) {
    setForm((current) => ({
      ...current,
      boxes: current.boxes.map((box, index) =>
        index !== boxIndex
          ? box
          : {
              ...box,
              items: box.items.filter((_, i) => i !== itemIndex),
            },
      ),
    }));
  }

  async function submit(event) {
    event.preventDefault();
    const validation = validateShipmentForm(form);
    setErrors(validation);
    if (Object.keys(validation).length > 0) return;

    setSaving(true);
    setError("");
    try {
      const created = await createShipment(form);
      navigate(`/shipments/${created.id}`);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to create the shipment",
      );
      setSaving(false);
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <Link
          to="/shipments"
          className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" aria-hidden="true" />
          Back to shipments
        </Link>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight">
          New shipment
        </h1>
        <p className="mt-1 text-sm text-muted-foreground">
          Ship an order. The shipping cost comes from the maintained rates.
        </p>
      </div>

      {error && (
        <p className="text-sm font-medium text-destructive" role="alert">
          {error}
        </p>
      )}

      <form onSubmit={submit} className="flex flex-col gap-6">
        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Order</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <div>
              <Label htmlFor="shipment-order" className="text-xs">
                Order to ship
              </Label>
              <select
                id="shipment-order"
                value={form.order_id}
                onChange={(event) => update("order_id", event.target.value)}
                className={`${fieldClasses} mt-1`}
              >
                <option value="">Choose an order</option>
                {orders.map((candidate) => (
                  <option key={candidate.id} value={candidate.id}>
                    #{candidate.order_number} — {candidate.customer_name}
                  </option>
                ))}
              </select>
              {errors.order_id && (
                <p className="mt-1 text-xs text-destructive">
                  {errors.order_id}
                </p>
              )}
            </div>

            {order && order.items.length > 0 ? (
              <div>
                <p className="text-xs text-muted-foreground">
                  Order lines
                </p>
                <ul className="mt-1 divide-y divide-border rounded-lg border border-border">
                  {order.items.map((item) => (
                    <li
                      key={item.id}
                      className="flex items-center justify-between gap-3 px-3 py-2 text-sm"
                    >
                      <span>{item.name}</span>
                      <span className="text-muted-foreground">
                        {item.quantity} × ${item.unit_price.toFixed(2)}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Shipment</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-3">
            <div>
              <Label htmlFor="shipment-carrier" className="text-xs">
                Carrier
              </Label>
              <Input
                id="shipment-carrier"
                value={form.carrier}
                onChange={(event) => update("carrier", event.target.value)}
                placeholder="Polar Parcel"
                className="mt-1"
              />
            </div>
            <div>
              <Label htmlFor="shipment-tracking" className="text-xs">
                Tracking number
              </Label>
              <Input
                id="shipment-tracking"
                value={form.tracking_number}
                onChange={(event) =>
                  update("tracking_number", event.target.value)
                }
                placeholder="TRK-12345"
                className="mt-1"
              />
            </div>
            <div>
              <Label htmlFor="shipment-eta" className="text-xs">
                Expected delivery
              </Label>
              <Input
                id="shipment-eta"
                type="date"
                value={form.estimated_delivery_date}
                onChange={(event) =>
                  update("estimated_delivery_date", event.target.value)
                }
                className="mt-1"
              />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Boxes</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-6">
            {form.boxes.map((box, boxIndex) => (
              <div
                key={boxIndex}
                className="flex flex-col gap-4 rounded-lg border border-border p-4"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium">Box {boxIndex + 1}</p>
                  {form.boxes.length > 1 && (
                    <Button
                      type="button"
                      size="sm"
                      variant="ghost"
                      onClick={() => removeBox(boxIndex)}
                    >
                      <Trash2 aria-hidden="true" />
                      Remove
                    </Button>
                  )}
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <Label
                      htmlFor={`box-${boxIndex}-method`}
                      className="text-xs"
                    >
                      Shipping method
                    </Label>
                    <select
                      id={`box-${boxIndex}-method`}
                      value={box.shipping_method_id}
                      onChange={(event) =>
                        updateBox(
                          boxIndex,
                          "shipping_method_id",
                          event.target.value,
                        )
                      }
                      className={`${fieldClasses} mt-1`}
                    >
                      <option value="">Choose a method</option>
                      {options.map((option) => (
                        <option
                          key={option.shipping_method_id}
                          value={option.shipping_method_id}
                        >
                          {option.shipping_method_name}
                        </option>
                      ))}
                    </select>
                    {errors[`box_${boxIndex}_method`] && (
                      <p className="mt-1 text-xs text-destructive">
                        {errors[`box_${boxIndex}_method`]}
                      </p>
                    )}
                  </div>
                  <div>
                    <Label
                      htmlFor={`box-${boxIndex}-vendor`}
                      className="text-xs"
                    >
                      Shipping vendor
                    </Label>
                    <select
                      id={`box-${boxIndex}-vendor`}
                      value={box.shipping_vendor_id}
                      onChange={(event) =>
                        updateBox(
                          boxIndex,
                          "shipping_vendor_id",
                          event.target.value,
                        )
                      }
                      className={`${fieldClasses} mt-1`}
                    >
                      <option value="">Choose a vendor</option>
                      {options.map((option) => (
                        <option
                          key={option.shipping_vendor_id}
                          value={option.shipping_vendor_id}
                        >
                          {option.shipping_vendor_name}
                          {option.vendor_rating
                            ? ` (${option.vendor_rating})`
                            : ""}
                        </option>
                      ))}
                    </select>
                    {errors[`box_${boxIndex}_vendor`] && (
                      <p className="mt-1 text-xs text-destructive">
                        {errors[`box_${boxIndex}_vendor`]}
                      </p>
                    )}
                  </div>
                </div>

                {options.length === 0 && order ? (
                  <p className="text-xs text-muted-foreground">
                    No shipping option is maintained for this customer&apos;s
                    destination region.
                  </p>
                ) : null}

                <div>
                  <p className="text-xs text-muted-foreground">
                    Order lines in this box
                  </p>
                  {box.items.map((item, itemIndex) => (
                    <div
                      key={itemIndex}
                      className="mt-2 flex flex-wrap items-end gap-3"
                    >
                      <div className="min-w-48 flex-1">
                        <Label
                          htmlFor={`box-${boxIndex}-item-${itemIndex}`}
                          className="text-xs"
                        >
                          Order line
                        </Label>
                        <select
                          id={`box-${boxIndex}-item-${itemIndex}`}
                          value={item.order_item_id}
                          onChange={(event) =>
                            updateItem(
                              boxIndex,
                              itemIndex,
                              "order_item_id",
                              event.target.value,
                            )
                          }
                          className={`${fieldClasses} mt-1`}
                        >
                          <option value="">Choose a line</option>
                          {(order?.items ?? []).map((orderItem) => (
                            <option
                              key={orderItem.id}
                              value={orderItem.id}
                            >
                              {orderItem.name} ({orderItem.quantity})
                            </option>
                          ))}
                        </select>
                      </div>
                      <div className="w-28">
                        <Label
                          htmlFor={`box-${boxIndex}-qty-${itemIndex}`}
                          className="text-xs"
                        >
                          Quantity
                        </Label>
                        <Input
                          id={`box-${boxIndex}-qty-${itemIndex}`}
                          type="number"
                          min="1"
                          value={item.quantity}
                          onChange={(event) =>
                            updateItem(
                              boxIndex,
                              itemIndex,
                              "quantity",
                              event.target.value,
                            )
                          }
                          className="mt-1"
                        />
                      </div>
                      {box.items.length > 1 && (
                        <Button
                          type="button"
                          size="sm"
                          variant="ghost"
                          onClick={() => removeItem(boxIndex, itemIndex)}
                        >
                          <Trash2 aria-hidden="true" />
                        </Button>
                      )}
                    </div>
                  ))}
                  {errors[`box_${boxIndex}_items`] && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors[`box_${boxIndex}_items`]}
                    </p>
                  )}
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    className="mt-2 self-start"
                    onClick={() => addItem(boxIndex)}
                  >
                    <Plus aria-hidden="true" />
                    Add a line
                  </Button>
                </div>
              </div>
            ))}

            <Button type="button" size="sm" variant="outline" onClick={addBox}>
              <Plus aria-hidden="true" />
              Add a box
            </Button>
          </CardContent>
        </Card>

        <div className="flex gap-2">
          <Button type="submit" disabled={saving}>
            {saving ? "Creating…" : "Create shipment"}
          </Button>
          <Link
            to="/shipments"
            className="inline-flex items-center rounded-lg px-3 py-2 text-sm hover:bg-muted"
          >
            Cancel
          </Link>
        </div>
      </form>
    </div>
  );
}

export default ShipmentNew;
