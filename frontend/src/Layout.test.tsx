/**
 * Tests for Layout component.
 * Validates: Requirements 8.2, 9.1, 9.2
 */
import { describe, it, expect, beforeAll, afterAll, afterEach } from "vitest";
import { render, cleanup } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { MemoryRouter } from "react-router-dom";
import Layout from "./Layout";

const COUNTER_ENDPOINT = import.meta.env.VITE_COUNTER_ENDPOINT;

let postCalled = false;

const server = setupServer(
  http.post(`${COUNTER_ENDPOINT}/home`, () => {
    postCalled = true;
    return HttpResponse.json({ count: 1 });
  })
);

beforeAll(() => server.listen());
afterEach(() => {
  server.resetHandlers();
  postCalled = false;
  document.body.className = "";
  cleanup();
});
afterAll(() => server.close());

describe("Layout", () => {
  it("does not make a counter fetch on mount", async () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Layout />
      </MemoryRouter>
    );

    // Wait a tick to allow any potential async fetch to fire
    await new Promise((resolve) => setTimeout(resolve, 50));

    expect(postCalled).toBe(false);
  });

  it('sets body class to "home" when route is /', () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Layout />
      </MemoryRouter>
    );

    expect(document.body.classList.contains("home")).toBe(true);
  });

  it("removes body class on unmount", () => {
    const { unmount } = render(
      <MemoryRouter initialEntries={["/"]}>
        <Layout />
      </MemoryRouter>
    );

    expect(document.body.classList.contains("home")).toBe(true);

    unmount();

    expect(document.body.classList.contains("home")).toBe(false);
  });
});
