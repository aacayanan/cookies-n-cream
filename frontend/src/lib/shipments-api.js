// Shipment data access. The API returns a shipment with its boxes, its
// activity history and its loss/damage records nested; the list endpoint
// returns a flatter summary. Forms are mapped to their payloads here, the
// same way customers-api.js maps the customer forms.
import { apiFetch } from "./api";

async function request(url, options) {
  const response = await apiFetch(url, options);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

// The shipment statuses the backend accepts, in workflow order.
export const SHIPMENT_STATUSES = [
  "pending",
  "packed",
  "shipped",
  "in_transit",
  "delivered",
  "delayed",
  "cancelled",
];

// The statuses a member may set: acknowledging receipt or reporting a delay
// (DEC-002, DEC-022). The backend enforces the same rule.
export const MEMBER_SETTABLE_STATUSES = ["delivered", "delayed"];

export const LOSS_DAMAGE_TYPES = ["lost", "damaged"];

export const VENDOR_RATINGS = ["preferred", "ok", "poor"];

function queryString(params) {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && String(value).trim() !== "") {
      search.set(key, String(value).trim());
    }
  });
  const encoded = search.toString();
  return encoded ? `?${encoded}` : "";
}

// --- Reading -----------------------------------------------------------------

export async function listShipments(filters = {}) {
  const body = await request(`/api/shipments${queryString(filters)}`);
  return body?.data ?? [];
}

export async function getShipment(id) {
  const body = await request(`/api/shipments/${encodeURIComponent(id)}`);
  return body?.data ?? null;
}

export async function listOrders() {
  const body = await request("/api/orders");
  return body?.data ?? [];
}

// --- Writing -----------------------------------------------------------------

export async function createShipment(form) {
  const body = await request("/api/shipments", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(form)),
  });
  return body?.data ?? null;
}

export async function updateShipment(id, form) {
  const body = await request(`/api/shipments/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(form)),
  });
  return body?.data ?? null;
}

export async function addShipmentEvent(id, form) {
  const body = await request(`/api/shipments/${encodeURIComponent(id)}/events`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      status: form.status || null,
      location: form.location?.trim() || null,
      notes: form.notes?.trim() || null,
    }),
  });
  return body?.data ?? null;
}

export async function recordLossDamage(id, form) {
  const body = await request(
    `/api/shipments/${encodeURIComponent(id)}/loss-damage`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        problem_type: form.problem_type,
        description: form.description?.trim() || "",
        shipping_vendor_id: form.shipping_vendor_id,
        cost: Number(form.cost) || 0,
        shipment_box_id: form.shipment_box_id || null,
      }),
    },
  );
  return body?.data ?? null;
}

// --- The reports (SHP-012/013/014) -------------------------------------------

export async function getReadyToShipReport() {
  const body = await request("/api/reports/shipments/ready-to-ship");
  return body?.data ?? [];
}

export async function getShippedNotDeliveredReport(filters = {}) {
  const body = await request(
    `/api/reports/shipments/shipped-not-delivered${queryString(filters)}`,
  );
  return body?.data ?? [];
}

export async function getLostDamagedReport(filters = {}) {
  const body = await request(
    `/api/reports/shipments/lost-damaged${queryString(filters)}`,
  );
  return { data: body?.data ?? [], summary: body?.summary ?? null };
}

// --- Forms -------------------------------------------------------------------

export function emptyShipmentForm() {
  return {
    order_id: "",
    carrier: "",
    tracking_number: "",
    estimated_delivery_date: "",
    reshipment_of_shipment_id: "",
    boxes: [
      {
        shipping_method_id: "",
        shipping_vendor_id: "",
        notes: "",
        items: [{ order_item_id: "", quantity: 1 }],
      },
    ],
  };
}

export function emptyLossDamageForm() {
  return {
    problem_type: "damaged",
    description: "",
    shipping_vendor_id: "",
    cost: "",
    shipment_box_id: "",
  };
}

export function emptyEventForm() {
  return { status: "", location: "", notes: "" };
}

function cleanItems(items) {
  return items
    .filter((item) => item.order_item_id)
    .map((item) => ({
      order_item_id: item.order_item_id,
      quantity: Number(item.quantity) || 0,
    }));
}

export function toPayload(form) {
  return {
    order_id: form.order_id || "",
    carrier: form.carrier?.trim() || null,
    tracking_number: form.tracking_number?.trim() || null,
    estimated_delivery_date: form.estimated_delivery_date || null,
    reshipment_of_shipment_id: form.reshipment_of_shipment_id || null,
    boxes: form.boxes.map((box) => ({
      shipping_method_id: box.shipping_method_id,
      shipping_vendor_id: box.shipping_vendor_id,
      notes: box.notes?.trim() || null,
      items: cleanItems(box.items),
    })),
  };
}

// Client-side validation mirrors the backend's minimums, so an incomplete
// form does not need a round trip to be rejected.
export function validateShipmentForm(form) {
  const errors = {};

  if (!form.order_id) errors.order_id = "Choose an order to ship.";
  if (!form.boxes.length) errors.boxes = "Add at least one box.";

  form.boxes.forEach((box, index) => {
    if (!box.shipping_method_id) {
      errors[`box_${index}_method`] = "Choose a shipping method.";
    }
    if (!box.shipping_vendor_id) {
      errors[`box_${index}_vendor`] = "Choose a shipping vendor.";
    }
    const lines = cleanItems(box.items);
    if (!lines.length) {
      errors[`box_${index}_items`] = "Add at least one order line.";
    }
    lines.forEach((line, lineIndex) => {
      if (line.quantity <= 0) {
        errors[`box_${index}_quantity_${lineIndex}`] =
          "Quantity must be greater than zero.";
      }
    });
  });

  return errors;
}

export function validateLossDamageForm(form) {
  const errors = {};

  if (!form.problem_type) errors.problem_type = "Choose what happened.";
  if (!form.description.trim()) errors.description = "Describe the problem.";
  if (!form.shipping_vendor_id) errors.shipping_vendor_id = "Choose a vendor.";
  if (form.cost === "" || Number(form.cost) < 0) {
    errors.cost = "Cost must be zero or more.";
  }

  return errors;
}
