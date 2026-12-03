// Report data access (C6). Each report is read-only and org-scoped by the
// backend; filters map to query-string parameters.
import { apiFetch } from "./api";

async function request(url) {
  const response = await apiFetch(url);
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(body?.error || "Unable to reach the server");
  }
  return body;
}

// Outstanding invoices (ORD-016). filters: { asOf: "YYYY-MM-DD", customerId }
export async function getOutstandingInvoices(filters = {}) {
  const params = new URLSearchParams();
  if (filters.asOf) params.set("as_of", filters.asOf);
  if (filters.customerId) params.set("customer_id", filters.customerId);
  const query = params.toString();
  const body = await request(
    `/api/reports/outstanding-invoices${query ? `?${query}` : ""}`,
  );
  return body?.data ?? null;
}

// Invoice lines grouped under their customer, keeping the server's order
// (customer name, then due date). Pure, so it is unit-tested.
export function groupInvoicesByCustomer(report) {
  if (!report) return [];
  const byId = new Map(
    (report.customers ?? []).map((customer) => [
      customer.customer_id,
      { ...customer, invoices: [] },
    ]),
  );
  for (const invoice of report.invoices ?? []) {
    if (!byId.has(invoice.customer_id)) {
      byId.set(invoice.customer_id, {
        customer_id: invoice.customer_id,
        customer_name: invoice.customer_name,
        invoice_count: 0,
        amount_due: 0,
        invoices: [],
      });
    }
    byId.get(invoice.customer_id).invoices.push(invoice);
  }
  return [...byId.values()];
}

// Inventory disposition summary (INV-010).
// filters: { period: "week" | "month" | "year", from, to, itemId }
export async function getInventoryDisposition(filters = {}) {
  const params = new URLSearchParams();
  if (filters.period) params.set("period", filters.period);
  if (filters.from) params.set("from", filters.from);
  if (filters.to) params.set("to", filters.to);
  if (filters.itemId) params.set("item_id", filters.itemId);
  const query = params.toString();
  const body = await request(
    `/api/reports/inventory-disposition${query ? `?${query}` : ""}`,
  );
  return body?.data ?? null;
}

// "2026-11-01" + "month" -> "Nov 2026"; week -> "Week of 11/30/2026";
// year -> "2026". Parsed as a local date so it never shifts a day.
export function formatPeriodLabel(periodStart, period) {
  const [year, month, day] = periodStart.split("-").map(Number);
  const date = new Date(year, month - 1, day);
  if (period === "year") return String(year);
  if (period === "month") {
    return date.toLocaleDateString("en-US", {
      month: "short",
      year: "numeric",
    });
  }
  return `Week of ${date.toLocaleDateString("en-US")}`;
}
