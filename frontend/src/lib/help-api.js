// Organization help overrides (GEN-019/020) on top of the built-in defaults
// in help-content.js.
//
// The overrides are loaded once per organization and shared by every
// FormField / ScreenHelp on the page through a tiny external store. If the
// API is unreachable, the store stays empty and the defaults are shown, so
// help never disappears because the backend is down.
import { useEffect, useSyncExternalStore } from "react";
import { apiFetch } from "./api";
import { currentUser } from "./auth";

let overrides = {}; // { [helpKey]: { body, updated_at } }
let loadedForOrg = null; // org id the current overrides belong to
let inFlight = null;
const listeners = new Set();

function emit() {
  for (const listener of listeners) listener();
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function getSnapshot() {
  return overrides;
}

async function request(url, options) {
  const response = await apiFetch(url, options);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

// Fetch the caller's org overrides unless they are already loaded. Safe to
// call from many components at once: concurrent calls share one request.
export function ensureHelpLoaded() {
  const orgId = currentUser()?.org?.id ?? null;
  if (!orgId) return Promise.resolve();
  if (loadedForOrg === orgId) return Promise.resolve();
  if (inFlight) return inFlight;
  if (loadedForOrg !== null) {
    // A different organization signed in: drop the previous org's text.
    overrides = {};
    loadedForOrg = null;
    emit();
  }

  inFlight = request("/api/help")
    .then((body) => {
      overrides = body?.data ?? {};
      loadedForOrg = orgId;
      emit();
    })
    .catch(() => {
      // Keep the defaults. Not marked loaded, so the next screen retries.
    })
    .finally(() => {
      inFlight = null;
    });
  return inFlight;
}

// Admin-only on the server; members get a 403 error message thrown here.
export async function saveHelp(key, text) {
  const body = await request(`/api/help/${encodeURIComponent(key)}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ body: text }),
  });
  const saved = body?.data;
  overrides = {
    ...overrides,
    [key]: { body: saved?.body ?? text, updated_at: saved?.updated_at ?? null },
  };
  emit();
  return saved;
}

// Remove the override so the built-in default shows again.
export async function resetHelp(key) {
  const response = await apiFetch(`/api/help/${encodeURIComponent(key)}`, {
    method: "DELETE",
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.error || "Unable to reset help");
  }
  const rest = { ...overrides };
  delete rest[key];
  overrides = rest;
  emit();
}

// Pure merge, exported for tests: the override text wins over the default.
export function resolveHelpText(key, defaultText, currentOverrides) {
  const custom = currentOverrides?.[key]?.body;
  return {
    text: custom || defaultText || "",
    isCustom: Boolean(custom),
  };
}

// { text, isCustom } for one help key, re-rendering when overrides change.
export function useHelpText(key, defaultText) {
  const current = useSyncExternalStore(subscribe, getSnapshot);
  useEffect(() => {
    ensureHelpLoaded();
  }, []);
  return resolveHelpText(key, defaultText, current);
}
