// Organization value lists (GEN-012) on top of the defaults in
// value-lists.js. Each list is fetched once per organization and shared by
// every field that uses it. If the API is unreachable the default is used.
import { useEffect, useSyncExternalStore } from "react";
import { apiFetch } from "./api";
import { currentUser } from "./auth";
import { getDefaultValueList } from "./value-lists";

let lists = {}; // { [listKey]: string[] } for lists the org has customized
let loaded = new Set(); // list keys fetched for loadedForOrg
let loadedForOrg = null;
const inFlight = new Map();
const listeners = new Set();

function emit() {
  for (const listener of listeners) listener();
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function getSnapshot() {
  return lists;
}

function url(key) {
  return `/api/value-lists/${encodeURIComponent(key)}`;
}

async function request(path, options) {
  const response = await apiFetch(path, options);
  const body =
    response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

export function ensureValueListLoaded(key) {
  const orgId = currentUser()?.org?.id ?? null;
  if (!orgId || !key) return Promise.resolve();
  if (loadedForOrg !== orgId) {
    // First load, or a different organization signed in.
    lists = {};
    loaded = new Set();
    loadedForOrg = orgId;
    emit();
  }
  if (loaded.has(key)) return Promise.resolve();
  if (inFlight.has(key)) return inFlight.get(key);

  const promise = request(url(key))
    .then((body) => {
      loaded.add(key);
      if (body?.data?.customized) {
        lists = { ...lists, [key]: body.data.values };
        emit();
      }
    })
    .catch(() => {
      // Keep the default; not marked loaded, so the next mount retries.
    })
    .finally(() => inFlight.delete(key));
  inFlight.set(key, promise);
  return promise;
}

// Admin-only on the server; a member's 403 message is thrown here.
export async function saveValueList(key, values) {
  const body = await request(url(key), {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ values }),
  });
  lists = { ...lists, [key]: body?.data?.values ?? values };
  emit();
}

export async function resetValueList(key) {
  await request(url(key), { method: "DELETE" });
  const rest = { ...lists };
  delete rest[key];
  lists = rest;
  emit();
}

// { values, isCustom } for one list, re-rendering when it changes.
export function useValueList(key) {
  const current = useSyncExternalStore(subscribe, getSnapshot);
  useEffect(() => {
    ensureValueListLoaded(key);
  }, [key]);
  const custom = current[key];
  return {
    values: custom ?? getDefaultValueList(key),
    isCustom: Boolean(custom),
  };
}
