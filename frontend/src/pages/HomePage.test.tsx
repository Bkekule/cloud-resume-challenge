/**
 * Tests for HomePage component.
 * Validates: Requirement 8.2
 */
import { describe, it, expect, beforeAll, afterAll, afterEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { MemoryRouter } from "react-router-dom";
import HomePage from "./HomePage";

const COUNTER_ENDPOINT = import.meta.env.VITE_COUNTER_ENDPOINT;

let postCalled = false;

const server = setupServer(
  http.post(`${COUNTER_ENDPOINT}/home`, () => {
    postCalled = true;
    return HttpResponse.json({ count: 7 });
  })
);

beforeAll(() => server.listen());
afterEach(() => {
  server.resetHandlers();
  postCalled = false;
});
afterAll(() => server.close());

describe("HomePage", () => {
  it("renders ViewCounter in the output", async () => {
    render(
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("7")).toBeInTheDocument();
    });
  });

  it("calls the counter POST endpoint on mount", async () => {
    render(
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(postCalled).toBe(true);
    });
  });
});
