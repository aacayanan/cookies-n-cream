import { describe, expect, it } from "vitest";
import {
  filterValues,
  getDefaultValueList,
  parseValueListText,
} from "./value-lists";

describe("filterValues", () => {
  const values = ["WA", "OR", "IA", "CA"];

  it("returns everything for an empty query", () => {
    expect(filterValues(values, "")).toEqual(values);
    expect(filterValues(values, undefined)).toEqual(values);
  });

  it("puts prefix matches before matches elsewhere, case-insensitively", () => {
    expect(filterValues(values, "a")).toEqual(["WA", "IA", "CA"]);
    expect(filterValues(["CA", "AL", "WA"], "a")).toEqual(["AL", "CA", "WA"]);
    expect(filterValues(values, "o")).toEqual(["OR"]);
  });
});

describe("parseValueListText", () => {
  it("trims, drops blanks and case-insensitive duplicates, keeps order", () => {
    expect(parseValueListText(" WA \nOR\n\nwa\nCA\n")).toEqual([
      "WA",
      "OR",
      "CA",
    ]);
  });
});

describe("default lists", () => {
  it("ships the 50 states plus DC for customer.state", () => {
    const states = getDefaultValueList("customer.state");
    expect(states).toHaveLength(51);
    expect(new Set(states).size).toBe(51);
  });

  it("returns an empty list for unknown keys", () => {
    expect(getDefaultValueList("nope")).toEqual([]);
  });
});
