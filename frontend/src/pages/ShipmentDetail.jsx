import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, CircleAlert, Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StatusPill } from "@/components/StatusPill";
import { isAdmin } from "@/lib/auth";
import {
  addShipmentEvent,
  emptyEventForm,
  emptyLossDamageForm,
  getShipment,
  recordLossDamage,
  SHIPMENT_STATUSES,
  validateLossDamageForm,
} from "@/lib/shipments-api";
import { listVendors } from "@/lib/shipping-catalog-api";
import { formatStatus } from "@/lib/format";

// Matches the Input component's styling so the selects blend in.
const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function formatDateTime(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleString();
}

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString();
}

function DetailRow({ label, children }) {
  return (
    <div className="flex flex-col gap-0.5">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="text-sm">{children}</dd>
    </div>
  );
}

function ShipmentDetail() {
  const { id } = useParams();
  const [shipment, setShipment] = useState(null);
  const [vendors, setVendors] = useState([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);
  const [showLossForm, setShowLossForm] = useState(false);
  const [lossForm, setLossForm] = useState(emptyLossDamageForm());
  const [lossErrors, setLossErrors] = useState({});
  const [eventForm, setEventForm] = useState(emptyEventForm());

  function load() {
    getShipment(id)
      .then((data) => {
        setShipment(data);
        setError("");
      })
      .catch((err) => {
        setError(
          err instanceof Error ? err.message : "Unable to load the shipment",
        );
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    load();
    listVendors()
      .then(setVendors)
      .catch(() => setVendors([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  if (loading) {
    return (
      <p className="text-sm text-muted-foreground">Loading shipment…</p>
    );
  }

  if (error || !shipment) {
    return (
      <div className="flex flex-col gap-4">
        <Link
          to="/shipments"
          className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="size-4" aria-hidden="true" />
          Back to shipments
        </Link>
        <p className="text-sm font-medium text-destructive" role="alert">
          {error || "Shipment not found"}
        </p>
      </div>
    );
  }

  const admin = isAdmin();

  async function submitEvent(event) {
    event.preventDefault();
    setError("");
    setNotice("");
    try {
      await addShipmentEvent(id, eventForm);
      setEventForm(emptyEventForm());
      setNotice("Event added to the activity history.");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to add the event");
    }
  }

  async function submitLossDamage(event) {
    event.preventDefault();
    const errors = validateLossDamageForm(lossForm);
    setLossErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setError("");
    setNotice("");
    try {
      await recordLossDamage(id, lossForm);
      setLossForm(emptyLossDamageForm());
      setShowLossForm(false);
      setNotice("Loss or damage recorded and a trouble ticket opened.");
      load();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to record the loss or damage",
      );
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
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">
            Shipment for {shipment.customer_name}
          </h1>
          <StatusPill status={shipment.status} />
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          Order #{shipment.order_number} · {shipment.tracking_number || "No tracking number"}
        </p>
      </div>

      {error && (
        <p
          className="text-sm font-medium text-destructive"
          role="alert"
        >
          {error}
        </p>
      )}
      {notice && (
        <p className="text-sm font-medium text-muted-foreground" role="status">
          {notice}
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Shipment</CardTitle>
          </CardHeader>
          <CardContent>
            <dl className="flex flex-col gap-4">
              <DetailRow label="Carrier">{shipment.carrier || "—"}</DetailRow>
              <DetailRow label="Tracking number">
                {shipment.tracking_number || "—"}
              </DetailRow>
              <DetailRow label="Shipped at">
                {formatDateTime(shipment.shipped_at)}
              </DetailRow>
              <DetailRow label="Expected delivery">
                {formatDate(shipment.estimated_delivery_date)}
              </DetailRow>
              <DetailRow label="Delivered at">
                {formatDateTime(shipment.delivered_at)}
              </DetailRow>
              <DetailRow label="Shipping cost">
                ${shipment.shipping_cost.toFixed(2)}
              </DetailRow>
              <DetailRow label="Destination">
                <address className="not-italic leading-relaxed">
                  {shipment.destination?.address_line_1 || "—"}
                  {shipment.destination?.address_line_2 ? (
                    <>
                      <br />
                      {shipment.destination.address_line_2}
                    </>
                  ) : null}
                  {shipment.destination?.city ? (
                    <>
                      <br />
                      {[
                        shipment.destination.city,
                        shipment.destination.state,
                        shipment.destination.postal_code,
                      ]
                        .filter(Boolean)
                        .join(", ")}
                    </>
                  ) : null}
                </address>
              </DetailRow>
              {shipment.reshipment_of_shipment_id ? (
                <DetailRow label="Reshipment of">
                  <Link
                    to={`/shipments/${shipment.reshipment_of_shipment_id}`}
                    className="underline underline-offset-4"
                  >
                    View the original shipment
                  </Link>
                </DetailRow>
              ) : null}
            </dl>
          </CardContent>
        </Card>

        <div className="flex flex-col gap-6 lg:col-span-2">
          <Card>
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>
                Boxes ({shipment.box_count})
              </CardTitle>
            </CardHeader>
            <CardContent>
              {shipment.boxes.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No boxes recorded for this shipment.
                </p>
              ) : (
                <ul className="divide-y divide-border">
                  {shipment.boxes.map((box) => (
                    <li
                      key={box.id}
                      className="flex flex-wrap items-center justify-between gap-3 py-3"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-medium">
                          Box {box.box_number}
                        </p>
                        <p className="truncate text-xs text-muted-foreground">
                          {box.shipping_method_name} ·{" "}
                          {box.shipping_vendor_name}
                          {box.shipping_vendor_rating
                            ? ` (${box.shipping_vendor_rating})`
                            : ""}
                        </p>
                      </div>
                      <span className="shrink-0 text-sm">
                        ${box.shipping_cost.toFixed(2)}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>Activity history</CardTitle>
            </CardHeader>
            <CardContent>
              {shipment.events.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  Nothing recorded yet.
                </p>
              ) : (
                <ol className="flex flex-col gap-4">
                  {shipment.events.map((event) => (
                    <li key={event.id} className="flex gap-3">
                      <span
                        className="mt-1.5 size-2 shrink-0 rounded-full bg-muted-foreground"
                        aria-hidden="true"
                      />
                      <div className="min-w-0">
                        <p className="text-sm font-medium">
                          {formatStatus(event.status)}
                          {event.location ? ` · ${event.location}` : ""}
                        </p>
                        {event.notes ? (
                          <p className="text-xs text-muted-foreground">
                            {event.notes}
                          </p>
                        ) : null}
                        <p className="text-xs text-muted-foreground">
                          {formatDateTime(event.occurred_at)}
                        </p>
                      </div>
                    </li>
                  ))}
                </ol>
              )}

              <form onSubmit={submitEvent} className="mt-6 flex flex-col gap-3 border-t border-border pt-4">
                <p className="text-sm font-medium">Add an entry</p>
                {admin ? (
                  <div>
                    <Label htmlFor="event-status" className="text-xs">
                      Status
                    </Label>
                    <select
                      id="event-status"
                      value={eventForm.status}
                      onChange={(event) =>
                        setEventForm((current) => ({
                          ...current,
                          status: event.target.value,
                        }))
                      }
                      className={`${fieldClasses} mt-1`}
                    >
                      <option value="">No status change</option>
                      {SHIPMENT_STATUSES.map((status) => (
                        <option key={status} value={status}>
                          {formatStatus(status)}
                        </option>
                      ))}
                    </select>
                  </div>
                ) : null}
                <div>
                  <Label htmlFor="event-notes" className="text-xs">
                    Note
                  </Label>
                  <Input
                    id="event-notes"
                    value={eventForm.notes}
                    onChange={(event) =>
                      setEventForm((current) => ({
                        ...current,
                        notes: event.target.value,
                      }))
                    }
                    placeholder="Received, thanks"
                    className="mt-1"
                  />
                </div>
                <div>
                  <Button type="submit" size="sm" className="self-start">
                    Add entry
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>Lost or damaged boxes</CardTitle>
            </CardHeader>
            <CardContent>
              {shipment.loss_damage.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No lost or damaged boxes recorded.
                </p>
              ) : (
                <ul className="divide-y divide-border">
                  {shipment.loss_damage.map((record) => (
                    <li key={record.id} className="py-3">
                      <p className="flex items-center gap-2 text-sm font-medium">
                        <CircleAlert
                          className="size-4 text-destructive"
                          aria-hidden="true"
                        />
                        {formatStatus(record.problem_type)}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {record.description}
                      </p>
                      <p className="mt-1 text-xs text-muted-foreground">
                        {record.shipping_vendor_name} · ${record.cost.toFixed(2)}
                        {record.ticket_id && (
                          <Link className="ml-2 font-medium underline" to={`/trouble-tickets?ticket=${record.ticket_id}`}>
                            Ticket #{record.ticket_number}
                          </Link>
                        )}
                      </p>
                    </li>
                  ))}
                </ul>
              )}

              {admin ? (
                showLossForm ? (
                  <form
                    onSubmit={submitLossDamage}
                    className="mt-4 flex flex-col gap-3 border-t border-border pt-4"
                  >
                    <p className="text-sm font-medium">
                      Record a lost or damaged box
                    </p>
                    <div>
                      <Label htmlFor="loss-type" className="text-xs">
                        What happened
                      </Label>
                      <select
                        id="loss-type"
                        value={lossForm.problem_type}
                        onChange={(event) =>
                          setLossForm((current) => ({
                            ...current,
                            problem_type: event.target.value,
                          }))
                        }
                        className={`${fieldClasses} mt-1`}
                      >
                        <option value="damaged">Damaged</option>
                        <option value="lost">Lost</option>
                      </select>
                    </div>
                    <div>
                      <Label htmlFor="loss-description" className="text-xs">
                        Description
                      </Label>
                      <Input
                        id="loss-description"
                        value={lossForm.description}
                        onChange={(event) =>
                          setLossForm((current) => ({
                            ...current,
                            description: event.target.value,
                          }))
                        }
                        placeholder="Crushed pallet on arrival"
                        className="mt-1"
                      />
                      {lossErrors.description && (
                        <p className="mt-1 text-xs text-destructive">
                          {lossErrors.description}
                        </p>
                      )}
                    </div>
                    <div>
                      <Label htmlFor="loss-vendor" className="text-xs">
                        Vendor
                      </Label>
                      <select
                        id="loss-vendor"
                        value={lossForm.shipping_vendor_id}
                        onChange={(event) =>
                          setLossForm((current) => ({
                            ...current,
                            shipping_vendor_id: event.target.value,
                          }))
                        }
                        className={`${fieldClasses} mt-1`}
                      >
                        <option value="">Choose a vendor</option>
                        {vendors.map((vendor) => (
                          <option key={vendor.id} value={vendor.id}>
                            {vendor.name}
                          </option>
                        ))}
                      </select>
                      {lossErrors.shipping_vendor_id && (
                        <p className="mt-1 text-xs text-destructive">
                          {lossErrors.shipping_vendor_id}
                        </p>
                      )}
                    </div>
                    <div>
                      <Label htmlFor="loss-cost" className="text-xs">
                        Cost
                      </Label>
                      <Input
                        id="loss-cost"
                        type="number"
                        min="0"
                        step="0.01"
                        value={lossForm.cost}
                        onChange={(event) =>
                          setLossForm((current) => ({
                            ...current,
                            cost: event.target.value,
                          }))
                        }
                        className="mt-1"
                      />
                      {lossErrors.cost && (
                        <p className="mt-1 text-xs text-destructive">
                          {lossErrors.cost}
                        </p>
                      )}
                    </div>
                    <div className="flex gap-2">
                      <Button type="submit" size="sm">
                        Record
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="ghost"
                        onClick={() => setShowLossForm(false)}
                      >
                        Cancel
                      </Button>
                    </div>
                  </form>
                ) : (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    className="mt-4 self-start"
                    onClick={() => setShowLossForm(true)}
                  >
                    <Plus aria-hidden="true" />
                    Record loss or damage
                  </Button>
                )
              ) : null}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

export default ShipmentDetail;
