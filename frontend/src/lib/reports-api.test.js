import { describe, expect, it } from "vitest";
import { formatPeriodLabel, groupInvoicesByCustomer } from "./reports-api";

describe("groupInvoicesByCustomer", () => {
  it("nests invoices under their customer in the server's order", () => {
    const report = {
      customers: [
        {
          customer_id: "a",
          customer_name: "Alpha",
          invoice_count: 2,
          amount_due: 30,
        },
        {
          customer_id: "b",
          customer_name: "Bravo",
          invoice_count: 1,
          amount_due: 5,
        },
      ],
      invoices: [
        { order_id: "1", customer_id: "a", customer_name: "Alpha" },
        { order_id: "2", customer_id: "a", customer_name: "Alpha" },
        { order_id: "3", customer_id: "b", customer_name: "Bravo" },
      ],
    };

    const groups = groupInvoicesByCustomer(report);

    expect(groups.map((g) => g.customer_name)).toEqual(["Alpha", "Bravo"]);
    expect(groups[0].invoices.map((i) => i.order_id)).toEqual(["1", "2"]);
    expect(groups[1].amount_due).toBe(5);
  });

  it("handles an empty or missing report", () => {
    expect(groupInvoicesByCustomer(null)).toEqual([]);
    expect(groupInvoicesByCustomer({ customers: [], invoices: [] })).toEqual(
      [],
    );
  });
});

describe("formatPeriodLabel", () => {
  it("labels weeks, months and years", () => {
    expect(formatPeriodLabel("2026-11-30", "week")).toBe("Week of 11/30/2026");
    expect(formatPeriodLabel("2026-11-01", "month")).toBe("Nov 2026");
    expect(formatPeriodLabel("2026-01-01", "year")).toBe("2026");
  });
});
