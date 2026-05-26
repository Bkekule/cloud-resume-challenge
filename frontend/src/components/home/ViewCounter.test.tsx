/**
 * Tests for ViewCounter component.
 * Validates: Requirement 8.2
 */
import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import ViewCounter from "./ViewCounter";

describe("ViewCounter", () => {
  it("renders the numeric count when provided as a prop", () => {
    render(<ViewCounter viewCount={42} />);
    expect(screen.getByText("42")).toBeInTheDocument();
  });

  it('renders "—" when viewCount prop is null', () => {
    render(<ViewCounter viewCount={null} />);
    expect(screen.getByText("—")).toBeInTheDocument();
  });
});
