import { expect, test } from '@playwright/test';

test('an actually empty PostgreSQL catalog has no fabricated cards or map pins', async ({ page, request }) => {
  for (const resource of ['tours', 'destinations', 'activities']) {
    const data = await (await request.get(`/api/v1/catalog/${resource}/`)).json();
    expect(data.data).toEqual([]);
    expect(data.meta.totalItems).toBe(0);
  }
  for (const route of ['/tours', '/search', '/destinations', '/activities', '/explore']) {
    await page.goto(route);
    await expect(page.getByText(/Chưa có dữ liệu phù hợp/)).toBeVisible();
    await expect(page.locator('.tour-card, .destination-card, .discovery-map a')).toHaveCount(0);
  }
  await page.goto('/');
  await expect(page.locator('.tilt-card')).toHaveCount(0);
});
