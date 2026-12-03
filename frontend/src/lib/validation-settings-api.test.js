import { describe, expect, it } from "vitest";
import { orderLimitsFromSettings } from "./validation-settings-api";
import { formatOrderLimitHelp, orderLimitFor } from "./orders-api";

describe("orderLimitsFromSettings", () => {
  it("maps the settings to per-status limits", () => {
    const limits = orderLimitsFromSettings([
      { key: "order_limit.ok", value: 4500 },
      { key: "order_limit.shaky", value: 250 },
      { key: "invoice.terms_days", value: 30 },
    ]);
    expect(limits).toEqual({ ok: 4500, shaky: 250, preferred: null });
  });

  it("falls back to the defaults", () => {
    expect(orderLimitsFromSettings([])).toEqual({
      ok: 3000,
      shaky: 500,
      preferred: null,
    });
  });
});

describe("order limits with org settings", () => {
  const limits = { ok: 4500, shaky: 250, preferred: null };

  it("looks up the limit for a status", () => {
    expect(orderLimitFor("shaky", limits)).toBe(250);
    expect(orderLimitFor("preferred", limits)).toBeNull();
    expect(orderLimitFor("unknown", limits)).toBe(4500);
    expect(orderLimitFor("ok")).toBe(3000);
  });

  it("describes the limits", () => {
    expect(formatOrderLimitHelp(limits)).toBe(
      "Preferred is unlimited, OK up to $4,500, Shaky up to $250 per order.",
    );
  });
});
