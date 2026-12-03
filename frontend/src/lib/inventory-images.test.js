import { describe, expect, it } from "vitest";
import { flavorImage } from "./inventory-images";

const SEEDED = [
  "classic-vanilla.jpg",
  "rich-chocolate.png",
  "strawberry-cream.jpg",
  "mint-chocolate-chip.webp",
  "cookies-n-cream.png",
  "salted-caramel.jpg",
];

describe("flavorImage", () => {
  it("resolves every seeded image filename", () => {
    for (const key of SEEDED) {
      expect(flavorImage(key), key).toMatch(/inventory-pictures/);
    }
  });

  it("returns null for a missing or unknown key", () => {
    expect(flavorImage(null)).toBeNull();
    expect(flavorImage("")).toBeNull();
    expect(flavorImage("not-a-flavor.jpg")).toBeNull();
  });
});
