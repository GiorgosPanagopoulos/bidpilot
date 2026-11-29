import { describe, expect, it } from "vitest";
import { lastTwelveMonths } from "../store/analyticsStore";

describe("lastTwelveMonths", () => {
  it("returns a one-year range ending today", () => {
    expect(lastTwelveMonths(new Date(2026, 10, 29))).toEqual({
      from: "2025-11-29",
      to: "2026-11-29",
    });
  });

  it("uses the local date near midnight", () => {
    expect(lastTwelveMonths(new Date(2026, 0, 1, 0, 30)).to).toBe("2026-01-01");
  });
});
