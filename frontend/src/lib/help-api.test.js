import { describe, expect, it } from "vitest";
import { resolveHelpText } from "./help-api";

describe("resolveHelpText", () => {
  it("uses the default when the org has no override", () => {
    expect(resolveHelpText("customer.name", "Default", {})).toEqual({
      text: "Default",
      isCustom: false,
    });
  });

  it("uses the org's edited text when there is one", () => {
    const overrides = { "customer.name": { body: "Edited" } };
    expect(resolveHelpText("customer.name", "Default", overrides)).toEqual({
      text: "Edited",
      isCustom: true,
    });
  });

  it("ignores overrides for other keys and handles missing input", () => {
    const overrides = { "customer.email": { body: "Edited" } };
    expect(resolveHelpText("customer.name", "Default", overrides).text).toBe(
      "Default",
    );
    expect(resolveHelpText("customer.name", undefined, undefined)).toEqual({
      text: "",
      isCustom: false,
    });
  });
});
