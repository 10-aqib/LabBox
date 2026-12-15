import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { AuthProvider } from "../context/AuthContext";
import apiClient from "../api/client";

vi.mock("../api/client", async () => {
  const actual = await vi.importActual("../api/client");
  return {
    ...actual,
    default: {
      get: vi.fn(),
      post: vi.fn(),
      put: vi.fn(),
      delete: vi.fn(),
    },
  };
});

describe("Landing and Authentication Flows", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("renders LabBox landing page hero, features, and navigation", () => {
    render(
      <MemoryRouter initialEntries={["/"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(
      screen.getByText(/Your Programming Lab\. Anywhere\. Anytime\./i)
    ).toBeInTheDocument();
    expect(screen.getByText(/Instant Lab Provisioning/i)).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: /How It Works/i })
    ).toBeInTheDocument();
    expect(screen.getAllByText(/Get Started/i).length).toBeGreaterThan(0);
  });

  it("validates login form and toggles password visibility", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    const passwordInput = screen.getByLabelText(/^Password$/i);
    expect(passwordInput).toHaveAttribute("type", "password");

    const toggleBtn = screen.getByRole("button", { name: /show password/i });
    await user.click(toggleBtn);
    expect(passwordInput).toHaveAttribute("type", "text");

    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(
      screen.getByText(/Please enter your email address and password/i)
    ).toBeInTheDocument();
  });

  it("submits login to backend and navigates student to /student", async () => {
    const user = userEvent.setup();
    apiClient.post.mockResolvedValueOnce({
      data: {
        access_token: "tok-123",
        refresh_token: "ref-123",
        user: {
          id: 1,
          email: "aqib@labbox.edu",
          full_name: "Muhammad Aqib",
          role: "student",
        },
      },
    });
    apiClient.get.mockResolvedValueOnce({
      data: {
        user: { id: 1, full_name: "Muhammad Aqib", role: "student" },
        templates: [],
        sessions: [],
        recent_activity: [],
        infrastructure: { docker: { available: false } },
      },
    });

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    await user.type(screen.getByLabelText(/email address/i), "aqib@labbox.edu");
    await user.type(screen.getByLabelText(/^password$/i), "Password123");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(apiClient.post).toHaveBeenCalledWith("/auth/login", {
        email: "aqib@labbox.edu",
        password: "Password123",
        portal: "student",
      });
    });

    expect(
      await screen.findByText(/Welcome back, Muhammad Aqib!/i)
    ).toBeInTheDocument();
  });
});
