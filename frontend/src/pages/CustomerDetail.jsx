import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Pencil, Trash2 } from "lucide-react";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { StatusPill } from "@/components/StatusPill";
import FormField from "@/components/FormField";
import ValueListInput from "@/components/ValueListInput";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { isAdmin } from "@/lib/auth";
import {
  customerToForm,
  deleteCustomer,
  getCustomer,
  updateCustomer,
  validateCustomerForm,
} from "@/lib/customers-api";
import { listRegions } from "@/lib/shipping-catalog-api";
import { cn } from "@/lib/utils";

// Matches the Input component's styling so the edit-mode <select> blends in.
const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function displayDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleDateString();
}

function AddressBlock({ title, address, description }) {
  return (
    <Card data-print-card>
      <CardHeader className="border-b border-border pb-4">
        <CardTitle>{title}</CardTitle>
        {description && (
          <p className="text-xs text-muted-foreground">{description}</p>
        )}
      </CardHeader>
      <CardContent>
        {address ? (
          <address className="text-sm not-italic leading-relaxed">
            {address.address_line_1}
            {address.address_line_2 ? (
              <>
                <br />
                {address.address_line_2}
              </>
            ) : null}
            <br />
            {[address.city, address.state, address.postal_code]
              .filter(Boolean)
              .join(", ")}
          </address>
        ) : (
          <p className="text-sm text-muted-foreground">Not provided.</p>
        )}
      </CardContent>
    </Card>
  );
}

function CustomerDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [customer, setCustomer] = useState(null);
  const [status, setStatus] = useState("loading");
  const [loadError, setLoadError] = useState("");
  const [isEditing, setIsEditing] = useState(false);
  const [form, setForm] = useState(customerToForm({}));
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);
  const [isDeleting, setIsDeleting] = useState(false);
  const [prevId, setPrevId] = useState(id);
  const [regions, setRegions] = useState([]);

  // The shipping region decides which shipping options apply to this
  // customer's destination (SHP-004).
  useEffect(() => {
    listRegions()
      .then(setRegions)
      .catch(() => setRegions([]));
  }, []);

  // Reset the page when navigating between customers — adjust state during
  // render (React's recommended pattern; setState-in-effect is banned).
  if (prevId !== id) {
    setPrevId(id);
    setCustomer(null);
    setStatus("loading");
    setIsEditing(false);
    setErrors({});
    setMessage("");
  }

  useEffect(() => {
    let ignore = false;
    getCustomer(id)
      .then((record) => {
        if (ignore) return;
        if (!record) {
          setStatus("notfound");
          return;
        }
        setCustomer(record);
        setForm(customerToForm(record));
        setStatus("ready");
      })
      .catch((error) => {
        if (ignore) return;
        if (error instanceof Error && /not found/i.test(error.message)) {
          setStatus("notfound");
        } else {
          setLoadError(
            error instanceof Error ? error.message : "Unable to load customer",
          );
          setStatus("error");
        }
      });
    return () => {
      ignore = true;
    };
  }, [id]);

  function update(field) {
    return (event) => {
      const value = event.target.value;
      setForm((prev) => ({ ...prev, [field]: value }));
      setErrors((prev) =>
        prev[field] ? { ...prev, [field]: undefined } : prev,
      );
    };
  }

  function handleEdit() {
    setForm(customerToForm(customer));
    setErrors({});
    setMessage("");
    setIsEditing(true);
  }

  function handleCancel() {
    setForm(customerToForm(customer));
    setErrors({});
    setMessage("");
    setIsEditing(false);
  }

  async function handleSave(event) {
    event.preventDefault();

    const nextErrors = validateCustomerForm(form);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    setMessage("");
    setIsSaving(true);
    try {
      const updated = await updateCustomer(customer.id, form);
      setCustomer(updated);
      setForm(customerToForm(updated));
      setIsEditing(false);
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to save customer",
      );
    } finally {
      setIsSaving(false);
    }
  }

  async function handleDelete() {
    if (!window.confirm(`Delete “${customer.name}”? This cannot be undone.`)) {
      return;
    }

    setMessage("");
    setIsDeleting(true);
    try {
      await deleteCustomer(customer.id);
      navigate("/customers");
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to delete customer",
      );
      setIsDeleting(false);
    }
  }

  if (status === "loading") {
    return <p className="text-sm text-muted-foreground">Loading customer…</p>;
  }

  if (status === "notfound") {
    return (
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Customer not found
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          No customer with id “{id}”.
        </p>
        <Link
          to="/customers"
          className={cn(buttonVariants({ variant: "outline" }), "mt-4")}
        >
          Back to customers
        </Link>
      </div>
    );
  }

  if (status === "error") {
    return (
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Customers</h1>
        <p className="mt-2 text-sm font-medium text-destructive" role="alert">
          {loadError}
        </p>
        <Link
          to="/customers"
          className={cn(buttonVariants({ variant: "outline" }), "mt-4")}
        >
          Back to customers
        </Link>
      </div>
    );
  }

  return (
    <div>
      <header data-print-only className="mb-6 border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Customer record · printed {new Date().toLocaleDateString()}
        </p>
      </header>

      <Link
        to="/customers"
        data-print-hide
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Back to customers
      </Link>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">
            {customer.name}
          </h1>
          <StatusPill status={customer.status} />
        </div>
        <div className="flex items-center gap-2" data-print-hide>
          <ScreenHelp
            screen={isEditing ? "customer-edit" : "customer-detail"}
          />
          {!isEditing && <PrintButton />}
          {!isEditing && isAdmin() && (
            <>
              <Button variant="outline" className="gap-2" onClick={handleEdit}>
                <Pencil className="size-4" aria-hidden="true" />
                Edit
              </Button>
              <Button
                variant="destructive"
                className="gap-2"
                onClick={handleDelete}
                disabled={isDeleting}
              >
                <Trash2 className="size-4" aria-hidden="true" />
                {isDeleting ? "Deleting…" : "Delete"}
              </Button>
            </>
          )}
        </div>
      </div>
      <p className="mt-2 text-sm text-muted-foreground">
        Added {displayDate(customer.created_at)}
        {customer.phone ? ` · ${customer.phone}` : ""}
      </p>

      {message && (
        <p className="mt-4 text-sm font-medium text-destructive" role="alert">
          {message}
        </p>
      )}

      {isEditing ? (
        <form onSubmit={handleSave} noValidate>
          <Card className="mt-6">
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>Edit customer</CardTitle>
              <p className="text-xs text-muted-foreground">
                Fields marked <span className="text-destructive">*</span> are
                required.
              </p>
            </CardHeader>
            <CardContent className="flex flex-col gap-4">
              <FormField
                id="edit-name"
                helpKey="customer.name"
                label="Name"
                error={errors.name}
              >
                <Input
                  id="edit-name"
                  value={form.name}
                  onChange={update("name")}
                />
              </FormField>
              <div className="grid gap-4 sm:grid-cols-2">
                <FormField
                  id="edit-email"
                  helpKey="customer.email"
                  label="Email"
                  error={errors.email}
                >
                  <Input
                    id="edit-email"
                    type="email"
                    value={form.email}
                    onChange={update("email")}
                  />
                </FormField>
                <FormField
                  id="edit-phone"
                  helpKey="customer.phone"
                  label="Phone"
                >
                  <Input
                    id="edit-phone"
                    type="tel"
                    value={form.phone}
                    onChange={update("phone")}
                  />
                </FormField>
              </div>
              <FormField
                id="edit-status"
                helpKey="customer.status"
                label="Status"
              >
                <select
                  id="edit-status"
                  value={form.status}
                  onChange={update("status")}
                  className={fieldClasses}
                >
                  <option value="preferred">Preferred</option>
                  <option value="ok">OK</option>
                  <option value="shaky">Shaky</option>
                </select>
              </FormField>

              <h3 className="text-sm font-medium">Shipping address</h3>
              <FormField
                id="edit-address-line-1"
                helpKey="customer.address_line_1"
                label="Address line 1"
                error={errors.address_line_1}
              >
                <Input
                  id="edit-address-line-1"
                  value={form.address_line_1}
                  onChange={update("address_line_1")}
                />
              </FormField>
              <FormField
                id="edit-address-line-2"
                helpKey="customer.address_line_2"
                label="Address line 2"
              >
                <Input
                  id="edit-address-line-2"
                  value={form.address_line_2}
                  onChange={update("address_line_2")}
                />
              </FormField>
              <div className="grid gap-4 sm:grid-cols-3">
                <FormField id="edit-city" helpKey="customer.city" label="City">
                  <Input
                    id="edit-city"
                    value={form.city}
                    onChange={update("city")}
                  />
                </FormField>
                <FormField
                  id="edit-state"
                  helpKey="customer.state"
                  label="State"
                >
                  <ValueListInput
                    id="edit-state"
                    listKey="customer.state"
                    value={form.state}
                    onChange={update("state")}
                  />
                </FormField>
                <FormField
                  id="edit-postal"
                  helpKey="customer.postal_code"
                  label="Postal code"
                >
                  <Input
                    id="edit-postal"
                    value={form.postal_code}
                    onChange={update("postal_code")}
                  />
                </FormField>
              </div>
              <FormField
                id="edit-region"
                helpKey="customer.region_id"
                label="Shipping region"
                error={errors.region_id}
              >
                <select
                  id="edit-region"
                  value={form.region_id}
                  onChange={update("region_id")}
                  className={fieldClasses}
                >
                  <option value="">No region</option>
                  {regions.map((region) => (
                    <option key={region.id} value={region.id}>
                      {region.name}
                    </option>
                  ))}
                </select>
              </FormField>

              <h3 className="text-sm font-medium">Billing address</h3>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  className="size-4 accent-primary"
                  checked={form.billingSame}
                  onChange={(event) => {
                    const checked = event.target.checked;
                    setForm((prev) => ({ ...prev, billingSame: checked }));
                    setErrors((prev) =>
                      prev.billing_line_1
                        ? { ...prev, billing_line_1: undefined }
                        : prev,
                    );
                  }}
                />
                Same as shipping address
              </label>

              {!form.billingSame && (
                <>
                  <FormField
                    id="edit-billing-line-1"
                    helpKey="customer.billing_line_1"
                    label="Billing address line 1"
                    error={errors.billing_line_1}
                  >
                    <Input
                      id="edit-billing-line-1"
                      value={form.billing_line_1}
                      onChange={update("billing_line_1")}
                    />
                  </FormField>
                  <FormField
                    id="edit-billing-line-2"
                    helpKey="customer.billing_line_2"
                    label="Billing address line 2"
                  >
                    <Input
                      id="edit-billing-line-2"
                      value={form.billing_line_2}
                      onChange={update("billing_line_2")}
                    />
                  </FormField>
                  <div className="grid gap-4 sm:grid-cols-3">
                    <FormField
                      id="edit-billing-city"
                      helpKey="customer.billing_city"
                      label="City"
                    >
                      <Input
                        id="edit-billing-city"
                        value={form.billing_city}
                        onChange={update("billing_city")}
                      />
                    </FormField>
                    <FormField
                      id="edit-billing-state"
                      helpKey="customer.billing_state"
                      label="State"
                    >
                      <ValueListInput
                        id="edit-billing-state"
                        listKey="customer.state"
                        value={form.billing_state}
                        onChange={update("billing_state")}
                      />
                    </FormField>
                    <FormField
                      id="edit-billing-postal"
                      helpKey="customer.billing_postal"
                      label="Postal code"
                    >
                      <Input
                        id="edit-billing-postal"
                        value={form.billing_postal}
                        onChange={update("billing_postal")}
                      />
                    </FormField>
                  </div>
                </>
              )}

              <FormField id="edit-notes" helpKey="customer.notes" label="Notes">
                <textarea
                  id="edit-notes"
                  value={form.notes}
                  onChange={update("notes")}
                  rows={3}
                  className={cn(fieldClasses, "h-auto resize-y py-2")}
                />
              </FormField>
            </CardContent>
            <div className="flex justify-end gap-3 px-(--card-spacing) pb-(--card-spacing)">
              <Button type="button" variant="ghost" onClick={handleCancel}>
                Cancel
              </Button>
              <Button type="submit" disabled={isSaving}>
                {isSaving ? "Saving…" : "Save changes"}
              </Button>
            </div>
          </Card>
        </form>
      ) : (
        <div className="mt-6 grid gap-4 lg:grid-cols-2">
          <Card data-print-card>
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>Contact</CardTitle>
            </CardHeader>
            <CardContent>
              <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
                <dt className="text-muted-foreground">Email</dt>
                <dd className="truncate">{customer.email || "—"}</dd>
                <dt className="text-muted-foreground">Phone</dt>
                <dd className="tabular-nums">{customer.phone || "—"}</dd>
                <dt className="text-muted-foreground">Status</dt>
                <dd>
                  <StatusPill status={customer.status} />
                </dd>
                <dt className="text-muted-foreground">Notes</dt>
                <dd>{customer.notes || "—"}</dd>
              </dl>
            </CardContent>
          </Card>

          <div className="space-y-4">
            <AddressBlock
              title="Shipping address"
              address={customer.shipping_address}
            />
            <AddressBlock
              title="Billing address"
              address={customer.billing_address}
            />
          </div>

          <Card>
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>Related orders</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="py-3 text-sm text-muted-foreground">
                No orders yet.
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="border-b border-border pb-4">
              <CardTitle>Related trouble tickets</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="py-3 text-sm text-muted-foreground">No tickets.</p>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

export default CustomerDetail;
