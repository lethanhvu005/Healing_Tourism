import { expect, test } from '@playwright/test';

test('tour safety and booking controls reflect the actual database response', async ({ request, page }) => {
  const list = await request.get('/api/v1/catalog/tours/?pageSize=1');
  expect(list.ok()).toBeTruthy();
  const rows = await list.json();
  const first = (rows.results ?? rows.data)[0];
  const response = await request.get(`/api/v1/catalog/tours/${first.slug}/`);
  expect(response.ok()).toBeTruthy();
  const tour = (await response.json()).data;
  await page.goto(`/tours/${tour.slug}`);
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(tour.title);
  const button = page.getByRole('button', { name: 'Đặt chỗ giữ vé (15 phút)' });
  const confirmed = tour.safetyRequirements.verifiedOrganizer && !tour.safetyRequirements.weatherAlertActive;
  if (tour.nextOpenDeparture) {
    if (confirmed) await expect(button).toBeEnabled();
    else await expect(button).toBeDisabled();
  }
  if (!confirmed) await expect(page.getByRole('status')).toContainText('hồ sơ an toàn cần được xác minh');
  if (!tour.safetyRequirements.insuranceIncluded) await expect(page.getByText('Chưa có xác nhận bảo hiểm')).toBeVisible();
});

test('missing safety has an honest unknown state without a fake supervision ratio', async ({ request, page }) => {
  const rows = await (await request.get('/api/v1/catalog/tours/?pageSize=1')).json();
  const first = (rows.results ?? rows.data)[0];
  const tour = (await (await request.get(`/api/v1/catalog/tours/${first.slug}/`)).json()).data;
  await page.route(`**/api/v1/catalog/tours/${first.slug}/`, route => route.fulfill({ json: { data: {
    ...tour, safetyRequirements: { verifiedOrganizer: false, insuranceIncluded: false }, insurance_info: '',
  } } }));
  await page.goto(`/tours/${first.slug}`);
  await expect(page.getByText('Tỷ lệ giám sát: Chưa cập nhật', { exact: false })).toBeVisible();
  await expect(page.getByRole('status').filter({ hasText: 'Chưa mở đặt chỗ' })).toBeVisible();
  if (tour.nextOpenDeparture) await expect(page.getByRole('button', { name: 'Đặt chỗ giữ vé (15 phút)' })).toBeDisabled();
  await expect(page.getByText('Đã bao gồm bảo hiểm', { exact: false })).toHaveCount(0);
});
