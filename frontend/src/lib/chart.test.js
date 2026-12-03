import { describe, expect, it } from "vitest";
import { areaPath, changeFrom, linePath, niceMax } from "./chart";

describe("niceMax", () => {
  it("rounds up to a friendly axis maximum", () => {
    expect(niceMax(0)).toBe(1);
    expect(niceMax(3)).toBe(5);
    expect(niceMax(7)).toBe(10);
    expect(niceMax(12)).toBe(20);
    expect(niceMax(120)).toBe(200);
    expect(niceMax(4500)).toBe(5000);
  });
});

describe("linePath", () => {
  it("maps the series onto the plot box, bottom to top", () => {
    expect(linePath([0, 10], { width: 100, height: 50, max: 10 })).toBe(
      "M0,50 L100,0",
    );
  });

  it("centers a single point", () => {
    expect(linePath([5], { width: 100, height: 50, max: 10 })).toBe("M50,25");
  });

  it("returns an empty path for an empty series", () => {
    expect(linePath([], { width: 100, height: 50, max: 10 })).toBe("");
  });

  it("clamps values above the axis maximum", () => {
    expect(linePath([20], { width: 100, height: 50, max: 10 })).toBe("M50,0");
  });
});

describe("areaPath", () => {
  it("closes the line to the baseline", () => {
    expect(areaPath([0, 10], { width: 100, height: 50, max: 10 })).toBe(
      "M0,50 L100,0 L100,50 L0,50 Z",
    );
  });

  it("returns an empty path for an empty series", () => {
    expect(areaPath([], { width: 100, height: 50, max: 10 })).toBe("");
  });
});

describe("changeFrom", () => {
  it("reports growth and decline", () => {
    expect(changeFrom(120, 100)).toEqual({
      direction: "up",
      label: "+20%",
    });
    expect(changeFrom(80, 100)).toEqual({
      direction: "down",
      label: "-20%",
    });
  });

  it("keeps one decimal for small changes", () => {
    expect(changeFrom(103.4, 100)).toEqual({
      direction: "up",
      label: "+3.4%",
    });
  });

  it("distinguishes a new metric from no activity at all", () => {
    expect(changeFrom(5, 0)).toEqual({ direction: "up", label: "New" });
    expect(changeFrom(0, 0)).toEqual({ direction: "flat", label: "—" });
  });
});
