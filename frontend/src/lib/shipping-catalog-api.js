// The maintained shipping catalogue (SHP-004/005/006): the global region
// list and the organization's shipping methods, vendors and rates. Every role
// may read; only an admin may write. The backend enforces that, so the
// frontend hides the controls for members.
import { apiFetch } from "./api";

async function request(url, options) {
  const response = await apiFetch(url, options);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

export async function listRegions() {
  const body = await request("/api/shipping/regions");
  return body?.data ?? [];
}

export async function listMethods() {
  const body = await request("/api/shipping/methods");
  return body?.data ?? [];
}

export async function listVendors() {
  const body = await request("/api/shipping/vendors");
  return body?.data ?? [];
}

export async function listRates() {
  const body = await request("/api/shipping/rates");
  return body?.data ?? [];
}

// The methods and authorized vendors valid for a destination (SHP-004/005).
// The region comes from the customer's shipping address unless one is given.
export async function getShippingOptions(params = {}) {
  const search = new URLSearchParams();
  if (params.customer_id) search.set("customer_id", params.customer_id);
  if (params.region_id) search.set("region_id", params.region_id);
  const encoded = search.toString();
  const body = await request(`/api/shipping/options${encoded ? `?${encoded}` : ""}`);
  return {
    options: body?.data ?? [],
    regionId: body?.region_id ?? null,
  };
}

export async function createCatalogueEntry(collection, payload) {
  const body = await request(`/api/shipping/${collection}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return body?.data ?? null;
}

export async function updateCatalogueEntry(collection, id, payload) {
  const body = await request(`/api/shipping/${collection}/${encodeURIComponent(id)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return body?.data ?? null;
}

export async function deleteCatalogueEntry(collection, id) {
  const response = await apiFetch(
    `/api/shipping/${collection}/${encodeURIComponent(id)}`,
    { method: "DELETE" },
  );
  if (response.status === 204) return;
  const body = await response.json().catch(() => null);
  throw new Error(body?.error || "Unable to delete the entry");
}

export function emptyRegionForm() {
  return { name: "", description: "", is_active: true };
}

export function emptyMethodForm() {
  return {
    name: "",
    shipping_type: "",
    region_id: "",
    description: "",
    is_active: true,
  };
}

export function emptyVendorForm() {
  return {
    name: "",
    shipping_type: "",
    region_id: "",
    rating: "ok",
    is_active: true,
  };
}

export function emptyRateForm() {
  return {
    shipping_vendor_id: "",
    shipping_method_id: "",
    region_id: "",
    rate: "",
    effective_from: "",
    is_active: true,
  };
}

export function toPayload(form) {
  const payload = {
    name: form.name?.trim() || "",
    is_active: form.is_active !== false,
  };

  if ("description" in form) payload.description = form.description?.trim() || null;
  if ("shipping_type" in form) {
    payload.shipping_type = form.shipping_type?.trim() || "";
  }
  if ("region_id" in form) payload.region_id = form.region_id || null;
  if ("rating" in form) payload.rating = form.rating || "ok";
  if ("shipping_vendor_id" in form) {
    payload.shipping_vendor_id = form.shipping_vendor_id || null;
  }
  if ("shipping_method_id" in form) {
    payload.shipping_method_id = form.shipping_method_id || null;
  }
  if ("rate" in form) payload.rate = Number(form.rate) || 0;
  if ("effective_from" in form) {
    payload.effective_from = form.effective_from || null;
  }

  return payload;
}

export function validateCatalogueForm(collection, form) {
  const errors = {};

  if (!form.name?.trim()) errors.name = "Name is required.";
  if (collection !== "regions" && !form.shipping_type?.trim()) {
    errors.shipping_type = "Shipping type is required.";
  }
  if (collection !== "regions" && !form.region_id) {
    errors.region_id = "Region is required.";
  }
  if (collection === "rates") {
    if (!form.shipping_vendor_id) {
      errors.shipping_vendor_id = "Shipping vendor is required.";
    }
    if (!form.shipping_method_id) {
      errors.shipping_method_id = "Shipping method is required.";
    }
    if (form.rate === "" || Number(form.rate) < 0) {
      errors.rate = "Rate must be zero or more.";
    }
  }

  return errors;
}
