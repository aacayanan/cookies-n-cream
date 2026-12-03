import { useEffect, useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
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
import { StatusPill } from "@/components/StatusPill";
import FormField from "@/components/FormField";
import ValueListInput from "@/components/ValueListInput";
import ScreenHelp from "@/components/ScreenHelp";
import { isAdmin } from "@/lib/auth";
import {
  createCustomer,
  emptyCustomerForm,
  validateCustomerForm,
} from "@/lib/customers-api";
import { listRegions } from "@/lib/shipping-catalog-api";
import { cn } from "@/lib/utils";

// Must match the Input component's styling so <select>s blend into the form.
const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function CustomerNew() {
  const navigate = useNavigate();
  const [form, setForm] = useState(emptyCustomerForm);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [regions, setRegions] = useState([]);

  // The shipping region decides which shipping options apply to this
  // customer's destination (SHP-004).
  useEffect(() => {
    listRegions()
      .then(setRegions)
      .catch(() => setRegions([]));
  }, []);

  function update(field) {
    return (event) => {
      const value = event.target.value;
      setForm((prev) => ({ ...prev, [field]: value }));
      // Clear this field's error as soon as the user edits it.
      setErrors((prev) =>
        prev[field] ? { ...prev, [field]: undefined } : prev,
      );
    };
  }

  async function handleSubmit(event) {
    event.preventDefault();

    const nextErrors = validateCustomerForm(form);
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) return;

    setMessage("");
    setIsSubmitting(true);
    try {
      const created = await createCustomer(form);
      navigate(created?.id ? `/customers/${created.id}` : "/customers");
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "Unable to connect to the backend",
      );
    } finally {
      setIsSubmitting(false);
    }
  }

  if (!isAdmin()) {
    return <Navigate to="/customers" replace />;
  }

  return (
    <div className="max-w-2xl">
      <Link
        to="/customers"
        className="inline-flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Back to customers
      </Link>

      <div className="mt-3 flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">Add customer</h1>
        <ScreenHelp screen="customer-new" />
      </div>
      <p className="mt-2 text-sm text-muted-foreground">
        Customer records are reused by orders, shipments, and trouble tickets.
        Fields marked <span className="text-destructive">*</span> are required.
      </p>

      <form onSubmit={handleSubmit} noValidate>
        <Card className="mt-6">
          <CardHeader>
            <CardTitle>Contact</CardTitle>
            <CardDescription>
              Name and contact details reused by orders and shipments.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <FormField
              id="name"
              helpKey="customer.name"
              label="Name"
              error={errors.name}
            >
              <Input
                id="name"
                value={form.name}
                onChange={update("name")}
                placeholder="ACME Distribution"
              />
            </FormField>

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                id="email"
                helpKey="customer.email"
                label="Email"
                error={errors.email}
              >
                <Input
                  id="email"
                  type="email"
                  value={form.email}
                  onChange={update("email")}
                  placeholder="orders@example.com"
                />
              </FormField>
              <FormField id="phone" helpKey="customer.phone" label="Phone">
                <Input
                  id="phone"
                  type="tel"
                  value={form.phone}
                  onChange={update("phone")}
                  placeholder="555-0142"
                />
              </FormField>
            </div>

            <FormField id="status" helpKey="customer.status" label="Status">
              <select
                id="status"
                value={form.status}
                onChange={update("status")}
                className={fieldClasses}
              >
                <option value="preferred">Preferred</option>
                <option value="ok">OK</option>
                <option value="shaky">Shaky</option>
              </select>
            </FormField>
            <div>
              <p className="mb-1.5 text-xs text-muted-foreground">Preview:</p>
              <StatusPill status={form.status} />
            </div>
          </CardContent>
        </Card>

        <Card className="mt-4">
          <CardHeader>
            <CardTitle>Shipping address</CardTitle>
            <CardDescription>
              Street address, city, state, and postal code. Line 1 is required.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <FormField
              id="address_line_1"
              helpKey="customer.address_line_1"
              label="Address line 1"
              error={errors.address_line_1}
            >
              <Input
                id="address_line_1"
                value={form.address_line_1}
                onChange={update("address_line_1")}
                placeholder="1200 Harbor Blvd"
              />
            </FormField>
            <FormField
              id="address_line_2"
              helpKey="customer.address_line_2"
              label="Address line 2"
            >
              <Input
                id="address_line_2"
                value={form.address_line_2}
                onChange={update("address_line_2")}
                placeholder="Suite 400"
              />
            </FormField>
            <div className="grid gap-4 sm:grid-cols-3">
              <FormField id="city" helpKey="customer.city" label="City">
                <Input
                  id="city"
                  value={form.city}
                  onChange={update("city")}
                  placeholder="Seattle"
                />
              </FormField>
              <FormField id="state" helpKey="customer.state" label="State">
                <ValueListInput
                  id="state"
                  listKey="customer.state"
                  value={form.state}
                  onChange={update("state")}
                  placeholder="WA"
                />
              </FormField>
              <FormField
                id="postal_code"
                helpKey="customer.postal_code"
                label="Postal code"
              >
                <Input
                  id="postal_code"
                  value={form.postal_code}
                  onChange={update("postal_code")}
                  placeholder="98104"
                />
              </FormField>
            </div>
            <FormField
              id="region_id"
              helpKey="customer.region_id"
              label="Shipping region"
              error={errors.region_id}
            >
              <select
                id="region_id"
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
          </CardContent>
        </Card>

        <Card className="mt-4">
          <CardHeader>
            <CardTitle>Billing address</CardTitle>
            <CardDescription>
              Stored separately from shipping so orders keep the distinction.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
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
                  id="billing_line_1"
                  helpKey="customer.billing_line_1"
                  label="Address line 1"
                  error={errors.billing_line_1}
                >
                  <Input
                    id="billing_line_1"
                    value={form.billing_line_1}
                    onChange={update("billing_line_1")}
                    placeholder="1200 Harbor Blvd"
                  />
                </FormField>
                <FormField
                  id="billing_line_2"
                  helpKey="customer.billing_line_2"
                  label="Address line 2"
                >
                  <Input
                    id="billing_line_2"
                    value={form.billing_line_2}
                    onChange={update("billing_line_2")}
                    placeholder="Attn: Accounts Payable"
                  />
                </FormField>
                <div className="grid gap-4 sm:grid-cols-3">
                  <FormField
                    id="billing_city"
                    helpKey="customer.billing_city"
                    label="City"
                  >
                    <Input
                      id="billing_city"
                      value={form.billing_city}
                      onChange={update("billing_city")}
                      placeholder="Seattle"
                    />
                  </FormField>
                  <FormField
                    id="billing_state"
                    helpKey="customer.billing_state"
                    label="State"
                  >
                    <ValueListInput
                      id="billing_state"
                      listKey="customer.state"
                      value={form.billing_state}
                      onChange={update("billing_state")}
                      placeholder="WA"
                    />
                  </FormField>
                  <FormField
                    id="billing_postal"
                    helpKey="customer.billing_postal"
                    label="Postal code"
                  >
                    <Input
                      id="billing_postal"
                      value={form.billing_postal}
                      onChange={update("billing_postal")}
                      placeholder="98104"
                    />
                  </FormField>
                </div>
              </>
            )}
          </CardContent>
        </Card>

        <Card className="mt-4">
          <CardHeader>
            <CardTitle>Notes</CardTitle>
            <CardDescription>Optional internal notes.</CardDescription>
          </CardHeader>
          <CardContent>
            <FormField id="notes" helpKey="customer.notes" label="Notes">
              <textarea
                id="notes"
                value={form.notes}
                onChange={update("notes")}
                rows={3}
                className={cn(fieldClasses, "h-auto resize-y py-2")}
                placeholder="Delivery preferences, terms, account history…"
              />
            </FormField>
          </CardContent>
          {message && (
            <p
              className="px-(--card-spacing) text-sm font-medium text-destructive"
              role="alert"
            >
              {message}
            </p>
          )}
          <CardFooter className="mt-4 flex-col gap-3 sm:flex-row sm:justify-end">
            <Link
              to="/customers"
              className={cn(buttonVariants({ variant: "ghost" }))}
            >
              Cancel
            </Link>
            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Saving…" : "Save customer"}
            </Button>
          </CardFooter>
        </Card>
      </form>
    </div>
  );
}

export default CustomerNew;
