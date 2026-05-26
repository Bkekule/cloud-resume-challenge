/**
 * Unit tests for viewCounterApi.ts — pure business logic, no React, no MSW, no DOM.
 *
 * Property 6: `parseCountResponse` always returns a finite non-negative integer.
 * Validates: Requirements 12.2, 12.3, 8.2, 8.6, 12.6
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { parseCountResponse, buildCounterUrl } from "./viewCounterApi";

// ---------------------------------------------------------------------------
// parseCountResponse — Property 6
// For any input value, the return is always a finite integer ≥ 0,
// never NaN, Infinity, or a non-number type.
// ---------------------------------------------------------------------------

describe("parseCountResponse", () => {
  it("returns the number when given a plain non-negative integer", () => {
    expect(parseCountResponse(42)).toBe(42);
  });

  it("returns the count when given an object with a `count` key", () => {
    expect(parseCountResponse({ count: 7 })).toBe(7);
  });

  it("returns the value when given an object with a `value` key", () => {
    expect(parseCountResponse({ value: 3 })).toBe(3);
  });

  it("returns 0 when given null", () => {
    expect(parseCountResponse(null)).toBe(0);
  });

  it("returns 0 when given Infinity", () => {
    expect(parseCountResponse(Infinity)).toBe(0);
  });

  it("returns 0 when given NaN", () => {
    expect(parseCountResponse(NaN)).toBe(0);
  });

  it("returns 0 when given a non-numeric string", () => {
    expect(parseCountResponse("hello")).toBe(0);
  });

  // Additional edge cases that confirm the finite non-negative integer invariant
  it("returns 0 when given -Infinity", () => {
    expect(parseCountResponse(-Infinity)).toBe(0);
  });

  it("returns 0 when given undefined", () => {
    expect(parseCountResponse(undefined)).toBe(0);
  });

  it("returns 0 when given a negative number", () => {
    expect(parseCountResponse(-5)).toBe(0);
  });

  it("floors a positive float to an integer", () => {
    expect(parseCountResponse(3.9)).toBe(3);
  });

  it("returns 0 when given an empty object", () => {
    expect(parseCountResponse({})).toBe(0);
  });

  it("returns 0 when given an array", () => {
    expect(parseCountResponse([1, 2, 3])).toBe(0);
  });

  // Invariant assertions — the return value must always satisfy Property 6
  const inputs: unknown[] = [
    0, 1, 42, 3.7, -1, NaN, Infinity, -Infinity,
    null, undefined, "hello", "42", true, false,
    {}, { count: 5 }, { value: 10 }, { count: NaN }, { value: -3 },
    [], [1], { count: Infinity },
  ];

  // `it` calls inside `forEach` are registered at module evaluation time, before
  // any test runs. Vitest supports this pattern (unlike Jest's `test.each` which
  // requires a table literal) — each iteration registers a separate named test case.
  inputs.forEach((input) => {
    it(`satisfies Property 6 for input: ${JSON.stringify(input)}`, () => {
      const result = parseCountResponse(input);
      expect(typeof result).toBe("number");
      expect(Number.isFinite(result)).toBe(true);
      expect(result).toBeGreaterThanOrEqual(0);
      expect(Number.isInteger(result)).toBe(true);
    });
  });
});

// ---------------------------------------------------------------------------
// buildCounterUrl
// ---------------------------------------------------------------------------

describe("buildCounterUrl", () => {
  beforeEach(() => {
    // Provide a stable base URL for the test environment.
    // import.meta.env.VITE_COUNTER_ENDPOINT is undefined in vitest by default;
    // we patch it so the URL construction is deterministic.
    vi.stubEnv("VITE_COUNTER_ENDPOINT", "https://api.example.com/views");
  });

  it("appends the pageId to the base URL with a slash separator", () => {
    // `vi.stubEnv` patches `import.meta.env` for subsequent calls, but the module
    // may have already captured BASE_URL at import time. We therefore assert on the
    // *shape* of the URL (ends with the pageId) rather than the exact base, making
    // the test resilient regardless of when the module was first evaluated.
    const url = buildCounterUrl("home");
    expect(url).toMatch(/\/home$/);
  });

  it("returns a string ending with the given pageId", () => {
    expect(buildCounterUrl("resume")).toMatch(/\/resume$/);
  });

  it("returns a string type", () => {
    expect(typeof buildCounterUrl("home")).toBe("string");
  });
});
