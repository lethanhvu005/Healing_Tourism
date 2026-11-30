import { expect, test } from '@playwright/test';

test.describe('Healing Tourism — Database-Driven Catalog E2E', () => {
  test('renders live tours from PostgreSQL via Django API and navigates to Tour & Destination details', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: /Hành trình chữa lành/i })).toBeVisible();

    // Tours loaded from PostgreSQL
    await expect(page.locator('.tilt-card').first()).toBeVisible({ timeout: 10_000 });

    // Navigate to /tours and verify filter + empty state
    await page.getByRole('link', { name: 'Khám phá tour' }).first().click();
    await expect(page).toHaveURL(/\/tours/);
    await expect(page.locator('.tour-card').first()).toBeVisible();

    await page.getByLabel('Từ khóa tìm kiếm').fill('khong-ton-tai-xyz-999');
    await page.getByRole('button', { name: 'Tìm kiếm' }).click();
    await expect(page.getByText(/Chưa có dữ liệu phù hợp/i)).toBeVisible();

    await page.getByRole('button', { name: 'Đặt lại bộ lọc', exact: true }).click();
    await expect(page.locator('.tour-card').first()).toBeVisible();

    // Navigate to Tour Details
    await page.locator('.tour-card').first().click();
    await expect(page).toHaveURL(/\/tours\/.+/);
    await expect(page.locator('.detail-price strong')).toContainText('₫');

    // Navigate to Destinations and Destination Details
    await page.getByRole('link', { name: 'Điểm đến' }).first().click();
    await expect(page).toHaveURL(/\/destinations/);
    await expect(page.locator('.destination-card').first()).toBeVisible();

    await page.locator('.destination-card').first().click();
    await expect(page).toHaveURL(/\/destinations\/.+/);
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  });

  test('displays Error State without mock fallback when API is unavailable', async ({ page }) => {
    await page.route('**/api/v1/catalog/tours/**', (route) => route.abort('failed'));
    await page.goto('/tours');
    await expect(page.getByRole('alert')).toContainText(/Không thể tải dữ liệu từ máy chủ/i);
    await expect(page.locator('.tour-card')).toHaveCount(0);
  });
});
