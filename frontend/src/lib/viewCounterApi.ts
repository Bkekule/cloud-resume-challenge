// Base URL for the view counter API (e.g. "https://api.example.com/views").
// buildCounterUrl appends "/{pageId}" to form the full endpoint URL.
const BASE_URL = import.meta.env.VITE_COUNTER_ENDPOINT as string;

/**
 * Constructs the full URL for a given page's view counter endpoint.
 * No React imports — pure string operation.
 */
export function buildCounterUrl(pageId: string): string {
  return `${BASE_URL}/${pageId}`;
}

/**
 * Parses an API response value into a finite non-negative integer.
 * Handles: raw number, `{ count: n }`, `{ value: n }`, or any other input → 0.
 * Never returns NaN, Infinity, a negative number, or a non-number type.
 */
export function parseCountResponse(data: unknown): number {
  if (typeof data === "number") {
    // Math.floor guards against non-integer floats (e.g. 3.7 → 3).
    return Number.isFinite(data) && data >= 0 ? Math.floor(data) : 0;
  }
  if (data !== null && typeof data === "object") {
    const obj = data as Record<string, unknown>;
    // Prefer "count" (current API shape); fall back to "value".
    const val =
      "count" in obj ? obj["count"] : "value" in obj ? obj["value"] : undefined;
    const n = Number(val);
    if (Number.isFinite(n) && n >= 0) return Math.floor(n);
  }
  return 0;
}

/**
 * POSTs to the view counter endpoint for the given page and returns the
 * updated count. The server performs an atomic increment; no count value
 * is sent in the request body.
 */
export async function incrementPageView(pageId: string): Promise<number> {
  const res = await fetch(buildCounterUrl(pageId), { method: "POST" });
  const json: unknown = await res.json();
  return parseCountResponse(json);
}
