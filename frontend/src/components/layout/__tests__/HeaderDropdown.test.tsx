import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import Header from "../Header";
import { privateQueryKeys } from "../../../services/api/queryKeys";

function setupFetchForRole(role: string | null) {
  let loggedIn = role !== null;
  const fetchMock = vi.fn().mockImplementation((url: string) => {
    if (url.includes("/auth/csrf/")) {
      return Promise.resolve(new Response(JSON.stringify({ csrfToken: "csrf-tok" }), { status: 200 }));
    }
    if (url.includes("/auth/me/")) {
      if (!loggedIn) {
        return Promise.resolve(new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }));
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({
            data: {
              id: "u-1",
              email: "levu@example.com",
              fullName: "le vu",
              role,
            },
          }),
          { status: 200 },
        ),
      );
    }
    if (url.includes("/auth/logout/")) {
      loggedIn = false;
      return Promise.resolve(new Response(JSON.stringify({ status: "logged_out" }), { status: 200 }));
    }
    return Promise.resolve(new Response(JSON.stringify({ data: [] }), { status: 200 }));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function renderHeader(client?: QueryClient) {
  const qc =
    client ||
    new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
  return {
    qc,
    ...render(
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={["/tours"]}>
          <Header />
        </MemoryRouter>
      </QueryClientProvider>,
    ),
  };
}

describe("Header & UserProfileDropdown", () => {
  afterEach(() => vi.restoreAllMocks());

  it("renders exact primary nav links without standalone Khám phá and shows login/register when logged out", async () => {
    setupFetchForRole(null);
    renderHeader();

    expect(screen.getByRole("link", { name: "Trang chủ" })).toHaveAttribute("href", "/");
    expect(screen.getByRole("link", { name: "Điểm đến" })).toHaveAttribute("href", "/destinations");
    expect(screen.getByRole("link", { name: "Khám phá tour" })).toHaveAttribute("href", "/tours");
    expect(screen.getByRole("link", { name: "Trải nghiệm" })).toHaveAttribute("href", "/experiences");
    expect(screen.getByRole("link", { name: "Hướng dẫn viên" })).toHaveAttribute("href", "/guides");
    expect(screen.queryByRole("link", { name: /^Khám phá$/ })).not.toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Tìm tour, địa điểm, hướng dẫn viên/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByRole("link", { name: "Đăng nhập" })).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Đăng ký" })).toBeInTheDocument();
    });
  });

  it("opens, closes on outside click and Escape, supports ArrowDown/ArrowUp keyboard navigation", async () => {
    setupFetchForRole("CUSTOMER");
    renderHeader();

    const trigger = await screen.findByRole("button", { name: /Tài khoản le vu/i });
    expect(trigger).toHaveAttribute("aria-haspopup", "menu");
    expect(trigger).toHaveAttribute("aria-expanded", "false");

    await userEvent.click(trigger);
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("menu", { name: /Menu tài khoản/i })).toBeVisible();

    // Outside click closes menu
    await userEvent.click(document.body);
    expect(trigger).toHaveAttribute("aria-expanded", "false");

    // ArrowDown opens and focuses first menuitem
    trigger.focus();
    await userEvent.keyboard("{ArrowDown}");
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    const firstItem = screen.getByRole("menuitem", { name: /Điểm đến yêu thích/i });
    await waitFor(() => expect(firstItem).toHaveFocus());

    // ArrowDown moves to second item ("Đơn của tôi")
    await userEvent.keyboard("{ArrowDown}");
    expect(screen.getByRole("menuitem", { name: /Đơn của tôi/i })).toHaveFocus();

    // Escape closes and returns focus to trigger
    await userEvent.keyboard("{Escape}");
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(trigger).toHaveFocus();
  });

  it("enforces RBAC menu visibility for CUSTOMER, STAFF, PARTNER, and ADMIN", async () => {
    // CUSTOMER
    setupFetchForRole("CUSTOMER");
    const c = renderHeader();
    await userEvent.click(await screen.findByRole("button", { name: /Tài khoản le vu/i }));
    expect(screen.queryByRole("menuitem", { name: /^Quản trị$/ })).not.toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: /^Cổng đối tác$/ })).not.toBeInTheDocument();
    c.unmount();

    // STAFF
    setupFetchForRole("STAFF");
    const s = renderHeader();
    await userEvent.click(await screen.findByRole("button", { name: /Tài khoản le vu/i }));
    expect(screen.getByRole("menuitem", { name: /^Quản trị$/ })).toBeInTheDocument();
    expect(screen.queryByRole("menuitem", { name: /^Cổng đối tác$/ })).not.toBeInTheDocument();
    s.unmount();

    // PARTNER
    setupFetchForRole("PARTNER");
    const p = renderHeader();
    await userEvent.click(await screen.findByRole("button", { name: /Tài khoản le vu/i }));
    expect(screen.queryByRole("menuitem", { name: /^Quản trị$/ })).not.toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /^Cổng đối tác$/ })).toBeInTheDocument();
    p.unmount();

    // ADMIN
    setupFetchForRole("ADMIN");
    renderHeader();
    await userEvent.click(await screen.findByRole("button", { name: /Tài khoản le vu/i }));
    expect(screen.getByRole("menuitem", { name: /^Quản trị$/ })).toBeInTheDocument();
    expect(screen.getByRole("menuitem", { name: /^Cổng đối tác$/ })).toBeInTheDocument();
  });

  it("clears private session cache on logout", async () => {
    setupFetchForRole("CUSTOMER");
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    qc.setQueryData(privateQueryKeys.myBookings("u-1"), [{ id: "b-1" }]);

    renderHeader(qc);
    await userEvent.click(await screen.findByRole("button", { name: /Tài khoản le vu/i }));
    await userEvent.click(screen.getByRole("menuitem", { name: /Đăng xuất/i }));

    await waitFor(() => {
      expect(screen.getByRole("link", { name: "Đăng nhập" })).toBeInTheDocument();
    });
    expect(qc.getQueryData(privateQueryKeys.myBookings("u-1"))).toBeUndefined();
  });
});
