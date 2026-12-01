import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { IDLE_TIMEOUT_MS, isExpired, isIdle } from "./session";

beforeEach(() => {
  vi.useFakeTimers();
});
afterEach(() => vi.useRealTimers());

describe("isExpired", () => {
  it("is false without a session or expires_at", () => {
    expect(isExpired(null, 1000)).toBe(false);
    expect(isExpired({}, 1000)).toBe(false);
  });

  it("detects an expired unix-seconds timestamp", () => {
    expect(isExpired({ expires_at: 1_999_999 }, 2_000_000)).toBe(true);
  });

  it("accepts a live session (seconds)", () => {
    expect(isExpired({ expires_at: 2_000_000 }, 1_999_999)).toBe(false);
  });

  it("treats millisecond timestamps as ms", () => {
    expect(isExpired({ expires_at: 2_000_000_000 }, 1_999_999)).toBe(false);
  });
});

describe("isIdle", () => {
  it("is false without a recorded last-activity value", () => {
    expect(isIdle(null, Date.now())).toBe(false);
  });

  it("is false while inside the idle window", () => {
    const now = 1_000_000;
    expect(isIdle(now - IDLE_TIMEOUT_MS + 1, now)).toBe(false);
  });

  it("is idle exactly at the boundary", () => {
    const now = 1_000_000;
    expect(isIdle(now - IDLE_TIMEOUT_MS, now)).toBe(true);
  });

  it("is idle past the boundary", () => {
    const now = 1_000_000;
    expect(isIdle(now - IDLE_TIMEOUT_MS - 1, now)).toBe(true);
  });

  it("honors a custom interval", () => {
    const now = 1_000_000;
    expect(isIdle(now - 10_000, now, 10_000)).toBe(true);
    expect(isIdle(now - 9_999, now, 10_000)).toBe(false);
  });
});
