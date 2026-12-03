// Order data access + form <-> payload mapping (C3).
//
// The server computes every total from the inventory price and the shipments'
// rate-derived shipping cost; this module never sends a client price or total.
import { apiFetch } from "./api";

export const ORDER_STATUSES = [
  "pending",
  "processing",
  "ready_to_ship",
  "shipped",
  "delivered",
  "cancelled",
];

// ORD-012: the order-total limits by customer status. `null` is unlimited.
export const ORDER_LIMITS = {
  ok: 3000,
  shaky: 500,
  preferred: null,
};

// One-line description of the limits, e.g. for the order form header.
// `limits` is the org's limits (useOrderLimits, GEN-011); defaults otherwise.
export function formatOrderLimitHelp(limits = ORDER_LIMITS) {
  const dollars = (value) => `$${Number(value).toLocaleString("en-US")}`;
  return `Preferred is unlimited, OK up to ${dollars(limits.ok)}, Shaky up to ${dollars(limits.shaky)} per order.`;
}

export const ORDER_LIMIT_HELP = formatOrderLimitHelp();

async function request(url, options) {
  const response = await apiFetch(url, options);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = new Error(body?.error || "Unable to reach the server");
    error.body = body;
    error.status = response.status;
    throw error;
  }
  return body;
}

export async function listOrders() {
  const body = await request("/api/orders");
  return body?.data ?? [];
}

export async function getOrder(id) {
  const body = await request(`/api/orders/${encodeURIComponent(id)}`);
  return body?.data ?? null;
}

export async function listInventory() {
  const body = await request("/api/inventory");
  return body?.data ?? [];
}

export async function createOrder(form) {
  const body = await request("/api/orders", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(form)),
  });
  return body?.data ?? null;
}

export async function updateOrder(id, form) {
  const body = await request(`/api/orders/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(form)),
  });
  return body?.data ?? null;
}

// Metadata-only edit: omitting `lines` leaves the order's lines (and their
// reservations) untouched, which is the only safe edit after shipment.
export async function updateOrderMetadata(id, form) {
  const body = await request(`/api/orders/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      requested_shipping_type: form.requested_shipping_type.trim() || null,
      requested_receipt_date: form.requested_receipt_date || null,
      expected_ship_date: form.expected_ship_date || null,
      notes: form.notes.trim() || null,
    }),
  });
  return body?.data ?? null;
}

export async function cancelOrder(id) {
  const body = await request(`/api/orders/${encodeURIComponent(id)}/cancel`, {
    method: "POST",
  });
  return body?.data ?? null;
}

export async function recordPayment(id, payment) {
  const body = await request(
    `/api/orders/${encodeURIComponent(id)}/payments`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        received_on: payment.received_on,
        amount: Number(payment.amount) || 0,
        notes: payment.notes?.trim() || null,
      }),
    },
  );
  return body?.data ?? null;
}

export async function checkAvailability(lines, customerId = "") {
  const body = await request("/api/orders/availability", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      customer_id: customerId,
      lines: cleanLines(lines),
    }),
  });
  return body?.data ?? [];
}

export async function requestShortageTicket({ customer_id, lines, description }) {
  const body = await request("/api/orders/shortage-ticket", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      customer_id,
      lines: cleanLines(lines),
      description: description?.trim() || null,
    }),
  });
  return body?.data ?? null;
}

function cleanLines(lines) {
  return (lines ?? [])
    .filter((line) => line.inventory_item_id)
    .map((line) => ({
      inventory_item_id: line.inventory_item_id,
      quantity: Number(line.quantity) || 0,
    }));
}

export function emptyOrderForm() {
  return {
    customer_id: "",
    requested_shipping_type: "",
    requested_receipt_date: "",
    expected_ship_date: "",
    notes: "",
    lines: [{ inventory_item_id: "", quantity: 1 }],
  };
}

export function orderToForm(order) {
  const lines = (order?.order_items ?? order?.items ?? []).map((line) => ({
    inventory_item_id: line.inventory_item_id ?? line.inventory?.id ?? "",
    quantity: line.quantity ?? 1,
  }));
  return {
    customer_id: order?.customer_id ?? "",
    requested_shipping_type: order?.requested_shipping_type ?? "",
    requested_receipt_date: order?.requested_receipt_date ?? "",
    expected_ship_date: order?.expected_ship_date ?? "",
    notes: order?.notes ?? "",
    lines: lines.length ? lines : [{ inventory_item_id: "", quantity: 1 }],
  };
}

export function toPayload(form) {
  return {
    customer_id: form.customer_id,
    requested_shipping_type: form.requested_shipping_type.trim() || null,
    requested_receipt_date: form.requested_receipt_date || null,
    expected_ship_date: form.expected_ship_date || null,
    notes: form.notes.trim() || null,
    lines: cleanLines(form.lines),
  };
}

export function validateOrderForm(form, { requireLines = true } = {}) {
  const errors = {};
  if (requireLines && !form.customer_id) {
    errors.customer_id = "Choose a customer.";
  }

  const seen = new Set();
  form.lines.forEach((line, index) => {
    if (!line.inventory_item_id) {
      if (requireLines) errors[`line_${index}`] = "Choose an inventory item.";
      return;
    }
    if (seen.has(line.inventory_item_id)) {
      errors[`line_${index}`] = "An item may appear only once.";
    }
    seen.add(line.inventory_item_id);
    if (!Number(line.quantity) || Number(line.quantity) <= 0) {
      errors[`line_${index}`] = "Enter a quantity greater than zero.";
    }
  });

  if (requireLines && !Object.keys(errors).length && seen.size === 0) {
    errors.lines = "Add at least one order line.";
  }
  return errors;
}

export function orderLimitFor(customerStatus, limits = ORDER_LIMITS) {
  return customerStatus in limits ? limits[customerStatus] : limits.ok;
}
