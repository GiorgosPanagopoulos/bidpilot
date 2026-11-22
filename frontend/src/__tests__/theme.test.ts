import { afterEach, describe, expect, it } from "vitest";
import { nextPref, resolveTheme, setThemePref } from "../lib/theme";

describe("theme", () => {
  afterEach(() => localStorage.clear());

  it("resolves system from the OS preference", () => {
    expect(resolveTheme("system", true)).toBe("dark");
    expect(resolveTheme("system", false)).toBe("light");
    expect(resolveTheme("light", true)).toBe("light");
  });

  it("cycles system → light → dark → system", () => {
    expect([nextPref("system"), nextPref("light"), nextPref("dark")]).toEqual([
      "light",
      "dark",
      "system",
    ]);
  });

  it("stores an explicit choice and applies it to <html>", () => {
    setThemePref("dark");
    expect(localStorage.getItem("bidpilot-theme")).toBe("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
    setThemePref("system");
    expect(localStorage.getItem("bidpilot-theme")).toBeNull();
  });
});
