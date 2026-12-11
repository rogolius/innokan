import { describe, expect, it } from "vitest";

import { cn, formatBytes, formatDate, formatDateTime, initials } from "./utils";

describe("cn", () => {
  it("combină clase și rezolvă conflictelor tailwind", () => {
    expect(cn("p-2", "p-4")).toBe("p-4");
    expect(cn("text-sm", false && "hidden", "font-bold")).toBe("text-sm font-bold");
  });
});

describe("initials", () => {
  it("ia inițialele a maximum două nume", () => {
    expect(initials("Ion Popescu")).toBe("IP");
    expect(initials("Ana")).toBe("A");
    expect(initials("Maria Elena Popescu Ionescu")).toBe("ME");
  });
});

describe("formatBytes", () => {
  it("formatează corect unitățile", () => {
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(5 * 1024 * 1024)).toBe("5.0 MB");
  });
});

describe("formatDate", () => {
  it("returnează cratimă pentru null", () => {
    expect(formatDate(null)).toBe("–");
    expect(formatDate(undefined)).toBe("–");
  });

  it("formatează o dată ISO în română", () => {
    const result = formatDate("2026-12-11");
    expect(result).toContain("2026");
    expect(result).toContain("dec");
  });
});

describe("formatDateTime", () => {
  it("include ora și minutul", () => {
    const result = formatDateTime("2026-12-11T14:30:00");
    expect(result).toMatch(/\d{2}:\d{2}/);
  });
});
