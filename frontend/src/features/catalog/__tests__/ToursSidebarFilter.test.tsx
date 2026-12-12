import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import Tours from "../pages/ToursPage";

function LocationEcho() {
  const location = useLocation();
  return <output data-testid="url-search">{location.search}</output>;
}

function renderTours(initialPath = "/tours") {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[initialPath]}>
        <Tours />
        <LocationEcho />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe("Tours 2-Column Sidebar Filter", () => {
  afterEach(() => vi.restoreAllMocks());

  it("syncs sidebar clicks to URL query params, renders removable chips, and resets all filters", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((url: string) => {
        if (url.includes("/auth/me/")) {
          return Promise.resolve(new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }));
        }
        if (url.includes("/tours/filter-options/")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                provinces: ["Lâm Đồng"],
                destinations: [{ id: "d1", slug: "da-lat", name: "Đà Lạt", province: "Lâm Đồng" }],
                departureCities: ["TP. Hồ Chí Minh"],
                activities: [{ id: "a1", slug: "tam-rung", name: "Tắm rừng" }],
                guides: [{ id: "g1", slug: "minh-an", fullName: "Minh An", title: "HDV", avatarUrl: "" }],
                fitnessLevels: [{ value: "EASY", label: "Nhẹ nhàng" }],
                priceRanges: [
                  { key: "1m_2m", label: "1 – 2 triệu", minPriceVnd: 1000000, maxPriceVnd: 2000000 },
                ],
                durationOptions: [{ key: "2d1n", label: "2 ngày 1 đêm" }],
              }),
              { status: 200 },
            ),
          );
        }
        if (url.includes("/catalog/tours/")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                data: [
                  {
                    id: "t1",
                    title: "Tắm Rừng Thông Đà Lạt",
                    slug: "tam-rung-thong-da-lat",
                    summary: "Chữa lành giữa rừng thông",
                    basePriceVnd: 1500000,
                    durationDays: 2,
                    fitness_level: "EASY",
                    verifiedReviewCount: 0,
                    destination: {
                      id: "d1",
                      name: "Đà Lạt",
                      slug: "da-lat",
                      province: "Lâm Đồng",
                      summary: "",
                      description: "",
                    },
                  },
                ],
                meta: { page: 1, pageSize: 12, totalItems: 1, totalPages: 1 },
              }),
              { status: 200 },
            ),
          );
        }
        return Promise.resolve(new Response(JSON.stringify({ data: [] }), { status: 200 }));
      }),
    );

    renderTours("/tours?page=2");

    // 1. Click destination checkbox -> URL gets destination=da-lat and resets page
    const destCheckbox = await screen.findByLabelText("Đà Lạt");
    await userEvent.click(destCheckbox);

    await waitFor(() => {
      expect(screen.getByTestId("url-search").textContent).toContain("destination=da-lat");
      expect(screen.getByTestId("url-search").textContent).not.toContain("page=2");
    });
    expect(screen.getByText("Điểm đến: Đà Lạt")).toBeInTheDocument();

    // 2. Click price range pill -> URL gets minPriceVnd & maxPriceVnd
    await userEvent.click(screen.getByRole("button", { name: "1 – 2 triệu" }));
    await waitFor(() => {
      const search = screen.getByTestId("url-search").textContent || "";
      expect(search).toContain("minPriceVnd=1000000");
      expect(search).toContain("maxPriceVnd=2000000");
    });

    // 3. Remove single chip ("Điểm đến: Đà Lạt")
    await userEvent.click(screen.getByRole("button", { name: /Bỏ lọc Điểm đến: Đà Lạt/i }));
    await waitFor(() => {
      expect(screen.getByTestId("url-search").textContent).not.toContain("destination=da-lat");
      expect(screen.getByTestId("url-search").textContent).toContain("minPriceVnd=1000000");
    });

    // 4. Clear all filters
    const resetButtons = screen.getAllByRole("button", { name: /Xóa tất cả bộ lọc/i });
    await userEvent.click(resetButtons[0]);
    await waitFor(() => {
      expect(screen.getByTestId("url-search").textContent).toBe("");
    });
  });
});
