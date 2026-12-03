// Dashboard data access. The backend aggregates the caller's organization's
// counts, recent orders/shipments, low stock and open tickets in one call
// (GET /api/dashboard), so the page never fetches whole collections to count.
import { apiFetch } from "./api";

export async function getDashboard() {
  const response = await apiFetch("/api/dashboard");
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to load the dashboard");
  }
  return body?.data ?? null;
}
