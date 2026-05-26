/**
 * Tests for useViewCounter hook.
 * Validates: Requirement 8.2
 */
import { describe, it, expect, vi, beforeEach } from "vitest";
import { renderHook, waitFor } from "@testing-library/react";
import { useViewCounter } from "./useViewCounter";

vi.mock("lib/viewCounterApi", () => ({
  incrementPageView: vi.fn(),
}));

import { incrementPageView } from "lib/viewCounterApi";

const mockedIncrementPageView = vi.mocked(incrementPageView);

describe("useViewCounter", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("calls incrementPageView with the pageId on mount", async () => {
    mockedIncrementPageView.mockResolvedValue(1);

    renderHook(() => useViewCounter("home"));

    expect(mockedIncrementPageView).toHaveBeenCalledWith("home");
    expect(mockedIncrementPageView).toHaveBeenCalledTimes(1);
  });

  it("sets viewCount from the response count field", async () => {
    mockedIncrementPageView.mockResolvedValue(42);

    const { result } = renderHook(() => useViewCounter("home"));

    await waitFor(() => {
      expect(result.current).toBe(42);
    });
  });

  it("sets viewCount to 0 on fetch error", async () => {
    mockedIncrementPageView.mockRejectedValue(new Error("Network error"));

    const { result } = renderHook(() => useViewCounter("home"));

    await waitFor(() => {
      expect(result.current).toBe(0);
    });
  });
});
