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

// --- Trouble ticket statistics and export (TKT-010/011/012/013) --------------

function withQuery(path, params) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => value),
  ).toString();
  return query ? `${path}?${query}` : path;
}

export async function getOpenTicketSummary() {
  const body = await request("/api/reports/tickets/open-summary");
  return body?.data ?? null;
}

// filters: { period, from, to }
export async function getTicketProblems(filters = {}) {
  const body = await request(
    withQuery("/api/reports/tickets/problems", filters),
  );
  return body?.data ?? null;
}

// filters: { from, to }
export async function getTicketDailyStatus(filters = {}) {
  const body = await request(
    withQuery("/api/reports/tickets/daily-status", filters),
  );
  return body?.data ?? null;
}

// Download the ticket query as a CSV file (TKT-013). `filters` are the same
// query-string filters the Trouble tickets list uses. The request carries the
// session token, so it is fetched and saved rather than opened as a link.
export async function downloadTicketsCsv(filters = {}) {
  const response = await apiFetch(
    withQuery("/api/reports/tickets/export.csv", filters),
  );
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.error || "Unable to export tickets");
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `trouble-tickets-${new Date().toISOString().slice(0, 10)}.csv`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export const TICKET_PRIORITY_LABELS = {
  urgent: "Urgent",
  high: "High",
  medium: "Medium",
  low: "Low",
};
