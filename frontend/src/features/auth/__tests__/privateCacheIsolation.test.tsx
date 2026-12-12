import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../../../app/App";

describe("Issue #2: Private Query Cache Isolation across Session Changes", () => {
  afterEach(() => vi.restoreAllMocks());

  it("never leaks Account A bookings to Account B after logout/login within 30s staleTime", async () => {
    let activeUser: "A" | "B" | null = "A";

    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string, init?: RequestInit) => {
        if (url.includes("/auth/csrf/")) {
          return Promise.resolve(new Response(JSON.stringify({ csrfToken: "test-csrf" }), { status: 200 }));
        }
        if (url.includes("/auth/me/")) {
          if (!activeUser) {
            return Promise.resolve(new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }));
          }
          return Promise.resolve(
            new Response(
              JSON.stringify({
                data: {
                  id: `user-${activeUser}`,
                  email: `user-${activeUser.toLowerCase()}@example.com`,
                  role: "CUSTOMER",
                  fullName: `Account ${activeUser}`,
                },
              }),
              { status: 200 },
            ),
          );
        }
        if (url.includes("/auth/logout/")) {
          activeUser = null;
          return Promise.resolve(new Response(JSON.stringify({ status: "logged_out" }), { status: 200 }));
        }
        if (url.includes("/auth/login/")) {
          const body = init?.body ? JSON.parse(String(init.body)) : {};
          activeUser = String(body.email || "").includes("b") ? "B" : "A";
          return Promise.resolve(
            new Response(
              JSON.stringify({
                data: {
                  id: `user-${activeUser}`,
                  email: `user-${activeUser.toLowerCase()}@example.com`,
                  role: "CUSTOMER",
                  fullName: `Account ${activeUser}`,
                },
              }),
              { status: 200 },
            ),
          );
        }
        if (url.includes("/me/bookings/")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                data: [
                  {
                    id: `booking-${activeUser}`,
                    bookingCode: `PRIVATE-${activeUser}`,
                    status: "PENDING_PAYMENT",
                    guestCount: 1,
                    totalAmountVnd: 1000000,
                    finalAmountVnd: 1000000,
                    priceSnapshot: { tourTitle: `Tour ${activeUser}`, startDate: "2026-12-20" },
                    createdAt: "2026-11-30T00:00:00Z",
                  },
                ],
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(new Response(JSON.stringify({ data: [] }), { status: 200 }));
      }),
    );

    const sharedClient = new QueryClient({
      defaultOptions: { queries: { retry: false, staleTime: 30_000 } },
    });

    render(
      <QueryClientProvider client={sharedClient}>
        <MemoryRouter initialEntries={["/my-bookings"]}>
          <App />
        </MemoryRouter>
      </QueryClientProvider>,
    );

    // 1. Account A sees PRIVATE-A
    await waitFor(() => {
      expect(screen.getByText(/PRIVATE-A/)).toBeInTheDocument();
    });

    // 2. Account A logs out via UserProfileDropdown
    await userEvent.click(screen.getByRole("button", { name: /Tài khoản Account A/i }));
    await userEvent.click(screen.getByRole("menuitem", { name: /Đăng xuất/i }));
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: /Đăng nhập/i })).toBeInTheDocument();
    });

    // 3. Account B logs in on the same QueryClient within 30s
    await userEvent.type(screen.getByLabelText(/Email/i), "user-b@example.com");
    await userEvent.type(screen.getByLabelText(/Mật khẩu/i), "SecretPass123!");
    await userEvent.click(screen.getByRole("button", { name: /^Đăng nhập$/i }));

    await waitFor(() => {
      expect(screen.getByText("Account B")).toBeInTheDocument();
    });
    // React Router 7 commits navigation in a transition after the session update.
    // Wait for the destination before clicking; the old header can be detached.
    await screen.findByRole('region', { name: 'Hero Healing Tourism' });

    // 4. Account B navigates to "Đơn của tôi" via UserProfileDropdown and MUST NOT see PRIVATE-A
    await userEvent.click(screen.getByRole("button", { name: /Tài khoản Account B/i }));
    await userEvent.click(screen.getByRole("menuitem", { name: /Đơn của tôi/i }));
    await waitFor(() => {
      expect(screen.getByText(/PRIVATE-B/)).toBeInTheDocument();
    });
    expect(screen.queryByText(/PRIVATE-A/)).not.toBeInTheDocument();
  });
});
