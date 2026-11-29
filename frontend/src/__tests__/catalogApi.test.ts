import { afterEach, describe, expect, it, vi } from "vitest";
import { fetchTours } from "../catalogApi";

describe("catalog API", () => {
  afterEach(() => vi.restoreAllMocks());

  it("reads tours from the Django envelope without a mock fallback", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({ data: [{ id: "1", title: "Forest retreat" }] }), { status: 200 })));
    await expect(fetchTours("")).resolves.toEqual([{ id: "1", title: "Forest retreat" }]);
    expect(fetch).toHaveBeenCalledWith("/api/v1/catalog/tours/", expect.objectContaining({ credentials: "include" }));
  });
});
