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

describe("Student and Instructor Dashboards", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it("renders Student Dashboard templates and session confirmation dialog", async () => {
    const user = userEvent.setup();
    localStorage.setItem("labbox_access_token", "stu-token");
    localStorage.setItem(
      "labbox_user",
      JSON.stringify({ id: 1, full_name: "Aqib", role: "student" })
    );

    apiClient.get.mockImplementation((url) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: { user: { id: 1, full_name: "Aqib", role: "student" } },
        });
      }
      if (url === "/student/dashboard") {
        return Promise.resolve({
          data: {
            user: { id: 1, full_name: "Aqib", role: "student" },
            templates: [
              {
                id: 1,
                slug: "python",
                name: "Python 3.12",
                description: "Write Python",
                is_enabled: true,
                cpu_limit: 1,
                memory_limit_mb: 1024,
              },
              {
                id: 2,
                slug: "cpp",
                name: "C++",
                description: "Compile C++",
                is_enabled: true,
                cpu_limit: 1,
                memory_limit_mb: 1024,
              },
              {
                id: 3,
                slug: "mysql",
                name: "MySQL 8",
                description: "Query MySQL",
                is_enabled: true,
                cpu_limit: 1,
                memory_limit_mb: 1536,
              },
            ],
            sessions: [
              {
                id: 10,
                session_slug: "python-u1-abc",
                template_id: 1,
                template_slug: "python",
                template_name: "Python 3.12",
                status: "running",
                created_at: new Date().toISOString(),
                last_activity_at: new Date().toISOString(),
              },
            ],
            recent_activity: [],
            infrastructure: { docker: { available: true } },
          },
        });
      }
      return Promise.resolve({ data: {} });
    });

    render(
      <MemoryRouter initialEntries={["/student"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Python 3.12 Lab/i)).toBeInTheDocument();
    expect(screen.getByText(/Runtime Online/i)).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Stop Lab/i }));
    expect(screen.getByText(/Stop Lab Session/i)).toBeInTheDocument();
  });

  it("blocks student from accessing /instructor protected route", async () => {
    localStorage.setItem("labbox_access_token", "stu-token");
    localStorage.setItem(
      "labbox_user",
      JSON.stringify({ id: 1, full_name: "Aqib", role: "student" })
    );
    apiClient.get.mockResolvedValue({
      data: {
        user: { id: 1, full_name: "Aqib", role: "student" },
        templates: [],
        sessions: [],
        recent_activity: [],
        infrastructure: { docker: { available: false } },
      },
    });

    render(
      <MemoryRouter initialEntries={["/instructor"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Welcome back, Aqib!/i)).toBeInTheDocument();
    });
  });

  it("renders Instructor Dashboard and shows truthful unavailable telemetry state", async () => {
    localStorage.setItem("labbox_access_token", "inst-token");
    localStorage.setItem(
      "labbox_user",
      JSON.stringify({ id: 2, full_name: "Dr. Ahmed", role: "instructor" })
    );

    apiClient.get.mockImplementation((url) => {
      if (url === "/auth/me") {
        return Promise.resolve({
          data: { user: { id: 2, full_name: "Dr. Ahmed", role: "instructor" } },
        });
      }
      if (url === "/instructor/dashboard") {
        return Promise.resolve({
          data: {
            stats: {
              active_sessions: 0,
              running_containers: null,
              avg_cpu_percent: null,
              total_memory_mb: null,
              total_students: 4,
            },
            telemetry: {
              telemetry_source: "unavailable",
              docker: { available: false },
              prometheus: { available: false },
              timeseries: [],
            },
            lab_distribution: [
              { name: "Python 3.12", slug: "python", count: 0 },
              { name: "C++", slug: "cpp", count: 0 },
              { name: "MySQL 8", slug: "mysql", count: 0 },
            ],
            active_sessions: [],
            recent_events: [],
          },
        });
      }
      return Promise.resolve({ data: {} });
    });

    render(
      <MemoryRouter initialEntries={["/instructor"]}>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </MemoryRouter>
    );

    expect(await screen.findByText(/Dashboard Overview/i)).toBeInTheDocument();
    expect(screen.getByText(/Docker Unavailable/i)).toBeInTheDocument();
    expect(screen.getByText(/Telemetry Offline/i)).toBeInTheDocument();
  });
});

