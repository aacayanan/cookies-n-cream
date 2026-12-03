// Validation settings (GEN-011): business-rule parameters an organization's
// admins can change. The backend owns the list, defaults and allowed ranges
// and enforces them; the UI only displays and edits.
import { useEffect, useState } from "react";
import { apiFetch } from "./api";
import { ORDER_LIMITS } from "./orders-api";

async function request(url, options) {
  const response = await apiFetch(url, options);
  const body =
    response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

const url = (key) => `/api/settings/validation/${encodeURIComponent(key)}`;

export async function listValidationSettings() {
  const body = await request("/api/settings/validation");
  return body?.data ?? [];
}

export async function saveValidationSetting(key, value) {
  const body = await request(url(key), {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ value }),
  });
  return body?.data ?? null;
}

export async function resetValidationSetting(key) {
  await request(url(key), { method: "DELETE" });
}

// Settings list -> order limits in the ORDER_LIMITS shape. Missing values
// fall back to the built-in defaults. Pure, so it is unit-tested.
export function orderLimitsFromSettings(settings) {
  const byKey = Object.fromEntries(
    (settings ?? []).map((setting) => [setting.key, setting.value]),
  );
  return {
    ok: byKey["order_limit.ok"] ?? ORDER_LIMITS.ok,
    shaky: byKey["order_limit.shaky"] ?? ORDER_LIMITS.shaky,
    preferred: null,
  };
}

// The organization's current order limits for the order form. Starts with
// the defaults and updates once the settings load; the server enforces the
// real values either way.
export function useOrderLimits() {
  const [limits, setLimits] = useState(ORDER_LIMITS);
  useEffect(() => {
    let ignore = false;
    listValidationSettings()
      .then((settings) => {
        if (!ignore) setLimits(orderLimitsFromSettings(settings));
      })
      .catch(() => {});
    return () => {
      ignore = true;
    };
  }, []);
  return limits;
}
