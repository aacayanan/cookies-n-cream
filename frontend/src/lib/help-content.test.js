import { describe, expect, it } from "vitest";
import { FIELD_HELP, getFieldHelp, getScreenHelp } from "./help-content";
import { emptyCustomerForm, validateCustomerForm } from "./customers-api";

describe("help content", () => {
  it("every field entry has text and a boolean required flag", () => {
    for (const [key, entry] of Object.entries(FIELD_HELP)) {
      expect(entry.text, key).toBeTruthy();
      expect(typeof entry.required, key).toBe("boolean");
    }
  });

  it("returns null for unknown keys", () => {
    expect(getFieldHelp("nope.nothing")).toBeNull();
    expect(getScreenHelp("nope")).toBeNull();
  });

  it("customer fields that fail validation when empty are marked required", () => {
    const empty = { ...emptyCustomerForm(), billingSame: false };
    const failing = Object.keys(validateCustomerForm(empty));
    expect(failing.length).toBeGreaterThan(0);
    for (const field of failing) {
      expect(getFieldHelp(`customer.${field}`)?.required, field).toBe(true);
    }
  });
});
