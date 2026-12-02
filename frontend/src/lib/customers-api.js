// Customer data access + form <-> payload mapping. The API returns addresses
// nested as shipping_address / billing_address; the forms keep a flat shape
// (shipping fields plus billingSame + billing_* fields) and are mapped here.
import { apiFetch } from "./api";

// Shown under the status control: status is a credit/reliability tier that
// drives the order-size limits enforced at order entry (ORD-012).
export const CUSTOMER_STATUS_HELP =
  "Controls order-size limits: Preferred is unlimited, OK up to $3,000, Shaky up to $500.";

const ADDRESS_FIELDS = [
  "address_line_1",
  "address_line_2",
  "city",
  "state",
  "postal_code",
];

// The shipping region an address belongs to (SHP-004). It decides which
// shipping options apply to the destination, so it is part of the address
// rather than a separate field.
const REGION_FIELD = "region_id";

async function request(url, options) {
  const response = await apiFetch(url, options);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

export async function listCustomers(search = "") {
  const term = search.trim();
  const query = term ? `?search=${encodeURIComponent(term)}` : "";
  const body = await request(`/api/customers${query}`);
  return body?.data ?? [];
}

export async function getCustomer(id) {
  const body = await request(`/api/customers/${encodeURIComponent(id)}`);
  return body?.data ?? null;
}

export async function createCustomer(form) {
  const body = await request("/api/customers", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(form)),
  });
  return body?.data ?? null;
}

export async function updateCustomer(id, form) {
  const body = await request(`/api/customers/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(form)),
  });
  return body?.data ?? null;
}

export async function deleteCustomer(id) {
  const response = await apiFetch(`/api/customers/${encodeURIComponent(id)}`, {
    method: "DELETE",
  });
  if (response.status === 204) return;
  const body = await response.json().catch(() => null);
  throw new Error(body?.error || "Unable to delete customer");
}

function cleanAddress(source) {
  return {
    address_line_1: source.address_line_1?.trim() || null,
    address_line_2: source.address_line_2?.trim() || null,
    city: source.city?.trim() || null,
    state: source.state?.trim() || null,
    postal_code: source.postal_code?.trim() || null,
    [REGION_FIELD]: source[REGION_FIELD] || null,
  };
}

export function emptyCustomerForm() {
  return {
    name: "",
    email: "",
    phone: "",
    status: "ok",
    address_line_1: "",
    address_line_2: "",
    city: "",
    state: "",
    postal_code: "",
    region_id: "",
    billingSame: true,
    billing_line_1: "",
    billing_line_2: "",
    billing_city: "",
    billing_state: "",
    billing_postal: "",
    billing_region_id: "",
    notes: "",
  };
}

function sameAddress(a, b) {
  return [...ADDRESS_FIELDS, REGION_FIELD].every(
    (field) => (a?.[field] ?? null) === (b?.[field] ?? null),
  );
}

export function customerToForm(customer) {
  const shipping = customer.shipping_address ?? {};
  const billing = customer.billing_address ?? {};
  const billingSame = sameAddress(shipping, billing);

  return {
    name: customer.name ?? "",
    email: customer.email ?? "",
    phone: customer.phone ?? "",
    status: customer.status ?? "ok",
    address_line_1: shipping.address_line_1 ?? "",
    address_line_2: shipping.address_line_2 ?? "",
    city: shipping.city ?? "",
    state: shipping.state ?? "",
    postal_code: shipping.postal_code ?? "",
    region_id: shipping.region_id ?? "",
    billingSame,
    billing_line_1: billingSame ? "" : billing.address_line_1 ?? "",
    billing_line_2: billingSame ? "" : billing.address_line_2 ?? "",
    billing_city: billingSame ? "" : billing.city ?? "",
    billing_state: billingSame ? "" : billing.state ?? "",
    billing_postal: billingSame ? "" : billing.postal_code ?? "",
    billing_region_id: billingSame ? "" : billing.region_id ?? "",
    notes: customer.notes ?? "",
  };
}

export function toPayload(form) {
  const shipping = cleanAddress(form);
  const billing = form.billingSame
    ? { ...shipping }
    : cleanAddress({
        address_line_1: form.billing_line_1,
        address_line_2: form.billing_line_2,
        city: form.billing_city,
        state: form.billing_state,
        postal_code: form.billing_postal,
        region_id: form.billing_region_id,
      });

  return {
    name: form.name.trim(),
    email: form.email.trim(),
    phone: form.phone.trim(),
    status: form.status,
    notes: form.notes.trim(),
    shipping_address: shipping,
    billing_address: billing,
  };
}

// Client-side validation mirrors the backend's minimums (GEN-010): errors are
// collected per field and block the save until resolved.
export function validateCustomerForm(form) {
  const errors = {};
  if (!form.name.trim()) errors.name = "Name is required.";
  if (form.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email))
    errors.email = "Enter a valid email address.";
  if (!form.address_line_1.trim())
    errors.address_line_1 = "Shipping address line 1 is required.";
  if (!form.billingSame && !form.billing_line_1.trim())
    errors.billing_line_1 = "Billing address line 1 is required.";
  return errors;
}
