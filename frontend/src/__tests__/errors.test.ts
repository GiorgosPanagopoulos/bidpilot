import { describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import { errorMessage } from "../lib/errors";
import { deadlineLabel } from "../lib/format";

describe("errorMessage", () => {
  it("maps the demo limit to Greek", () => {
    expect(errorMessage(new ApiError("Demo limit reached", 429), "x")).toMatch(/όριο του demo/);
  });

  it("uses the fallback for unknown errors", () => {
    expect(errorMessage(new Error("boom"), "Κάτι πήγε στραβά")).toBe("Κάτι πήγε στραβά");
  });

  it("reports a network failure", () => {
    expect(errorMessage(new TypeError("Failed to fetch"), "x")).toMatch(/σύνδεση/);
  });
});

describe("deadlineLabel", () => {
  const now = new Date("2026-11-22T10:00:00Z");
  it.each([
    ["2026-11-20T10:00:00Z", "Έληξε"],
    ["2026-11-23T09:00:00Z", "Λήγει αύριο"],
    ["2026-12-02T10:00:00Z", "10 ημέρες"],
  ])("%s → %s", (iso, label) => {
    expect(deadlineLabel(iso, now)).toBe(label);
  });
});
