// Dashboard data access. The backend aggregates the caller's organization's
// counts, recent orders/shipments, low stock and open tickets in one call
// (GET /api/dashboard), so the page never fetches whole collections to count.
import { apiFetch } from "./api";

// `range` selects the trend chart window: "7d", "30d" (the backend default)
// or "90d".
export async function getDashboard({ range } = {}) {
  const query = range ? `?range=${encodeURIComponent(range)}` : "";
  const response = await apiFetch(`/api/dashboard${query}`);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to load the dashboard");
  }
  return body?.data ?? null;
}
