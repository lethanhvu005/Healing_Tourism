import { expect, test } from "@playwright/test";

test("destination filters stay local and accept Vietnamese without accents", async ({ page }) => {
  const requests: string[] = [];
  page.on("request", req => {
    if (new URL(req.url()).pathname === "/api/v1/catalog/destinations/") requests.push(req.url());
  });
  await page.goto("/destinations");
  await page.getByRole("button", { name: "Miền Trung" }).click();
  await expect(page).toHaveURL(/region=CENTRAL/);
  await page.getByLabel("Tìm điểm đến, tỉnh thành").fill("da nang");
  const cards = page.locator(".destination-card");
  await expect(cards.first()).toContainText("Đà Nẵng");
  await expect(cards.first().locator("img")).toHaveAttribute("srcset", /\.webp 400w/);
  await page.getByRole("button", { name: "Miền Bắc" }).click();
  await expect(page.getByText("Chưa có dữ liệu phù hợp")).toBeVisible();
  await page.getByRole("button", { name: "Đặt lại bộ lọc" }).click();
  await expect(page).toHaveURL(/\/destinations$/);
  await expect(cards.nth(1)).toBeVisible();
  expect(requests).toHaveLength(1);
});

test("mobile defers distant cards and restores focus when the tour filters close", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/tours");
  const photos = page.locator(".tour-card-media img");
  await expect.poll(() => photos.first().evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0);
  await expect(photos.last()).not.toHaveAttribute("src", /.+/);
  const opener = page.locator(".tours-mobile-filter-btn");
  await opener.click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(opener).toBeFocused();
  await photos.last().scrollIntoViewIfNeeded();
  await expect.poll(() => photos.last().evaluate((image: HTMLImageElement) => image.naturalWidth)).toBeGreaterThan(0);
  expect(await page.evaluate(() => document.body.scrollWidth)).toBeLessThanOrEqual(390);
});
