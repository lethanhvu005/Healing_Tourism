import { expect, test, type Page } from '@playwright/test';

async function prepare(page: Page) {
  await page.goto('/register');
  await page.getByLabel('Họ và tên').fill('Synthetic Checkout Customer');
  await page.getByLabel('Email', { exact: true }).fill(`checkout-${crypto.randomUUID()}@example.test`);
  await page.getByLabel('Mật khẩu (tối thiểu 8 ký tự)').fill('SyntheticCheckout!2096');
  await page.getByRole('button', { name: 'Đăng ký', exact: true }).click();
  await expect(page).not.toHaveURL(/\/register/);
  const list = await (await page.request.get('/api/v1/catalog/tours/?pageSize=30')).json();
  const row = (list.results ?? list.data).find((tour: any) => tour.safetySummary.organizerVerified && tour.nextOpenDeparture?.remainingSeats >= 2);
  expect(row).toBeTruthy();
  const tour = (await (await page.request.get(`/api/v1/catalog/tours/${row.slug}/`)).json()).data;
  await page.goto(`/checkout?tour=${tour.slug}&departureId=${tour.nextOpenDeparture.departureId}`);
  await expect(page.getByRole('heading', { name: 'Đặt tour', exact: true })).toBeVisible();
  await expect(page.getByLabel('Số điện thoại liên hệ')).toHaveValue('');
  await page.getByLabel('Số khách', { exact: true }).fill('2');
  await page.getByLabel('Họ tên khách 1').fill('Synthetic Adult');
  await page.getByLabel('Tuổi khách 1').fill('30');
  await page.getByLabel('Họ tên khách 2').fill('Synthetic Minor');
  await page.getByLabel('Tuổi khách 2').fill('14');
  await page.getByLabel('Người giám hộ khách 2').fill('Synthetic Adult');
  await page.getByLabel('Người giám hộ đồng ý cho khách 2 tham gia.').check();
  await page.getByLabel('Số điện thoại liên hệ').fill('0900000000');
  if (tour.packages.length) await page.getByLabel('Gói dịch vụ').selectOption(tour.packages[0].id);
  return tour;
}

test('lost response after committed hold retries one attempt without losing form or creating duplicate bookings', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 1000 });
  await prepare(page);
  const keys: string[] = [];
  let committedId = '';
  await page.route('**/api/v1/bookings/holds/', async route => {
    keys.push(route.request().headers()['idempotency-key']);
    if (keys.length === 1) {
      const committed = await route.fetch();
      expect(committed.status()).toBe(201);
      committedId = (await committed.json()).data.id;
      await route.abort('connectionfailed');
    } else await route.continue();
  });
  await page.getByRole('button', { name: 'Lấy báo giá' }).click();
  await expect(page.locator('.checkout-total')).toBeVisible();
  await page.getByLabel('Tôi đã đọc và đồng ý điều kiện tham gia, chính sách hủy và thời tiết.').check();
  await page.getByRole('button', { name: 'Xác nhận giữ chỗ (15 phút)' }).click();
  await expect(page.getByRole('alert')).toContainText('Chưa nhận được kết quả giữ chỗ');
  await expect(page.getByLabel('Họ tên khách 1')).toHaveValue('Synthetic Adult');
  await expect(page.getByLabel('Họ tên khách 2')).toHaveValue('Synthetic Minor');
  await expect(page.getByLabel('Số điện thoại liên hệ')).toHaveValue('0900000000');
  await page.evaluate(() => document.dispatchEvent(new Event('visibilitychange')));
  await expect(page.getByRole('button', { name: 'Thử lại yêu cầu giữ chỗ' })).toBeVisible();
  await page.getByRole('button', { name: 'Thử lại yêu cầu giữ chỗ' }).click();
  await expect(page).toHaveURL(new RegExp(`/my-bookings/${committedId}$`));
  expect(keys).toHaveLength(2);
  expect(keys[0]).toBe(keys[1]);
  const bookings = (await (await page.request.get('/api/v1/me/bookings/')).json()).results;
  expect(bookings).toHaveLength(1);
  expect(bookings[0].id).toBe(committedId);
  expect(bookings[0].guestCount).toBe(2);
  await expect(page.getByRole('status')).toHaveText('Chờ thanh toán');
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Lịch sử đơn' })).toBeVisible();
  await expect(page.getByText('Synthetic Minor · 14 tuổi', { exact: false })).toBeVisible();
});

test('mobile checkout rejects quote failures, retains inputs and invalidates old quotes after edits', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await prepare(page);
  await page.route('**/api/v1/bookings/quote/', route => route.fulfill({ status: 422, json: { detail: 'Synthetic quote unavailable', code: 'SAFETY_ALERT' } }));
  await page.getByRole('button', { name: 'Lấy báo giá' }).click();
  await expect(page.getByRole('alert')).toContainText('Synthetic quote unavailable');
  await expect(page.getByRole('button', { name: 'Xác nhận giữ chỗ (15 phút)' })).toBeDisabled();
  await expect(page.getByLabel('Họ tên khách 2')).toHaveValue('Synthetic Minor');
  await page.unroute('**/api/v1/bookings/quote/');
  await page.getByRole('button', { name: 'Lấy báo giá' }).click();
  await expect(page.locator('.checkout-total')).toBeVisible();
  await page.getByLabel('Tuổi khách 2').fill('15');
  await expect(page.locator('.checkout-total')).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Xác nhận giữ chỗ (15 phút)' })).toBeDisabled();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});
