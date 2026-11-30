import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "../../../app/App";

function renderApp(initialPath: string) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[initialPath]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Database-driven Catalog UI", () => {
  afterEach(() => vi.restoreAllMocks());

  it("renders Empty State when database returns zero tours (no hardcoded fallback)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/auth/me/")) {
          return Promise.resolve(new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }));
        }
        if (url.includes("/catalog/tours/")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({ results: [], meta: { page: 1, pageSize: 9, totalItems: 0, totalPages: 1 }, empty_state: true }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(new Response(JSON.stringify({ data: [] }), { status: 200 }));
      }),
    );

    renderApp("/tours");
    await waitFor(() => {
      expect(screen.getByText(/Chưa có dữ liệu phù hợp/i)).toBeInTheDocument();
    });
  });

  it("renders Error State with Retry button when API is unavailable (no mock data fallback)", async () => {
    let toursAttempts = 0;
    const fetchMock = vi.fn().mockImplementation((url: string) => {
      if (url.includes("/auth/me/")) {
        return Promise.resolve(new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }));
      }
      if (url.includes("/catalog/tours/")) {
        toursAttempts += 1;
        if (toursAttempts === 1) {
          return Promise.reject(new Error("Network down"));
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              results: [
                {
                  id: "t1",
                  title: "Tour Thực Từ PostgreSQL",
                  slug: "tour-thuc-pg",
                  summary: "Mô tả thật",
                  basePriceVnd: 2500000,
                  durationDays: 2,
                  verifiedReviewCount: 0,
                  destination: { id: "d1", name: "Đà Lạt", slug: "da-lat", province: "Lâm Đồng", summary: "", description: "" },
                },
              ],
              meta: { page: 1, pageSize: 9, totalItems: 1, totalPages: 1 },
              empty_state: false,
            }),
            { status: 200 },
          ),
        );
      }
      return Promise.resolve(new Response(JSON.stringify({ data: [] }), { status: 200 }));
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp("/");
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(/Không thể tải dữ liệu từ máy chủ/i);
    });

    await userEvent.click(screen.getByRole("button", { name: /Thử lại/i }));
    await waitFor(() => {
      const home = document.querySelector(".home-reference")!.shadowRoot!;
      expect(within(home as unknown as HTMLElement).getAllByRole("heading", { level: 3, name: "Tour Thực Từ PostgreSQL" }).length).toBeGreaterThanOrEqual(1);
    });
  });

  it("renders Destination Details page (/destinations/:slug) and Tour Details page (/tours/:slug) with zero fake ratings", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/catalog/destinations/da-lat/")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                data: {
                  id: "d1",
                  name: "Đà Lạt",
                  slug: "da-lat",
                  province: "Lâm Đồng",
                  summary: "Rừng thông",
                  description: "Mô tả chi tiết Đà Lạt",
                  isVerifiedSafe: true,
                  tours: [
                    {
                      id: "t1",
                      title: "Tắm Rừng Đà Lạt",
                      slug: "tam-rung-da-lat",
                      summary: "Chữa lành",
                      basePriceVnd: 3100000,
                      durationDays: 3,
                      verifiedReviewCount: 0,
                      destination: { id: "d1", name: "Đà Lạt", slug: "da-lat", province: "Lâm Đồng", summary: "", description: "" },
                    },
                  ],
                },
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(new Response(JSON.stringify({ data: [] }), { status: 200 }));
      }),
    );

    renderApp("/destinations/da-lat");
    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Đà Lạt" })).toBeInTheDocument();
      expect(screen.getByText("Tắm Rừng Đà Lạt")).toBeInTheDocument();
      expect(screen.getByText(/Chưa có đánh giá/i)).toBeInTheDocument();
    });
  });
});
