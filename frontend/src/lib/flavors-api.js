// Flavor catalogue data access. Name, description and image reference live in
// the database (product_flavors), so the inventory cards are not hard-coded.
import { apiFetch } from "./api";

export async function listFlavors() {
  const response = await apiFetch("/api/flavors");
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to load flavors");
  }
  return body?.data ?? [];
}
