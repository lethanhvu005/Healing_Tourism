import { expect, test, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import path from 'node:path';

function fixture(...args: string[]) {
  const backend = path.resolve('../backend');
  const python = process.platform === 'win32' ? path.join(backend, '.venv/Scripts/python.exe') : 'python';
  return JSON.parse(execFileSync(python, ['-m', 'tests.browser_operations', ...args], { cwd: backend, encoding: 'utf8', env: process.env }));
}
async function login(page: Page, role: string) {
  const data = fixture(role);
  await page.goto('/login?next=/management');
  await page.getByLabel('Email', { exact: true }).fill(data.email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill('SyntheticOperations!2098');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  if (role === 'ADMIN') {
    await expect(page.getByRole('heading', { name: 'Xác minh tài khoản quản trị' })).toBeVisible();
    expect((await page.request.get('/api/v1/operations/dashboard/')).status()).toBe(403);
    await page.getByLabel('Mã xác thực MFA').fill(fixture('otp', data.email).code);
    await page.getByRole('button', { name: 'Xác minh và tiếp tục' }).click();
  }
  await expect(page).toHaveURL(/\/management$/);
  return data;
}

test('admin MFA, DB reports, order cancellation, audit and customer access', async ({ page }) => {
  const data = await login(page, 'ADMIN');
  await expect(page.getByRole('heading', { name: 'Tổng quan', exact: true })).toBeVisible();
  const metrics = await (await page.request.get('/api/v1/operations/dashboard/')).json();
  expect(metrics.orderCount).toBeGreaterThan(0);
  await expect(page.locator('article').filter({ hasText: 'Đơn tạo trong kỳ' }).locator('strong')).toHaveText(String(metrics.orderCount));
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Xuất CSV receipts', exact: true }).click();
  expect((await download).suggestedFilename()).toBe('receipts.csv');
  await page.getByRole('link', { name: 'Đơn đặt tour', exact: true }).click();
  await page.getByLabel('Tìm trong đơn đặt tour').fill(data.bookingCode);
  await page.getByRole('button', { name: 'Áp dụng bộ lọc' }).click();
  await page.getByRole('link', { name: data.bookingCode, exact: true }).click();
  await expect(page.getByRole('heading', { name: data.bookingCode, exact: true })).toBeVisible();
  await page.getByLabel('Thao tác nghiệp vụ').selectOption('CANCEL');
  await page.getByLabel('Lý do nghiệp vụ').fill('Synthetic browser cancellation');
  await page.getByLabel(`Tôi xác nhận thao tác với đơn ${data.bookingCode}`).check();
  await page.getByRole('button', { name: 'Thực hiện thao tác', exact: true }).click();
  await expect.poll(async () => (await (await page.request.get(`/api/v1/operations/bookings/${data.bookingId}/`)).json()).status).toBe('CANCELLED');
  await page.reload();
  await expect(page.locator('pre').first()).toContainText('Synthetic operations browser order');
  await page.goto(`/management/customers/${data.customerId}`);
  page.once('dialog', dialog => dialog.accept());
  await page.getByRole('button', { name: 'Khóa đăng nhập', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Mở khóa đăng nhập', exact: true })).toBeVisible();
  await page.goto(`/management/audit?q=${data.bookingId}`);
  await expect(page.getByRole('cell', { name: /BOOKING_OPERATION/ })).toBeVisible();
  await page.goto('/management/catalog');
  await page.getByRole('link', { name: 'Tour và media', exact: true }).click();
  await expect(page).toHaveURL(/\/admin\/catalog\/tour\//);
  await expect(page.locator('#changelist')).toBeVisible();
});

test('staff role denies direct reports, finance dashboard and catalog while mobile orders remain usable', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await login(page, 'STAFF');
  await expect(page.getByRole('heading', { name: 'Đơn đặt tour', exact: true })).toBeVisible();
  await expect(page.getByRole('navigation', { name: 'Điều hướng quản trị' }).getByRole('link')).toHaveCount(1);
  expect((await page.request.get('/api/v1/operations/reports/')).status()).toBe(403);
  expect((await page.request.get('/admin/catalog/tour/', { maxRedirects: 0 })).status()).toBe(302);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({ path: 'test-results/operations-mobile.png', fullPage: true });
  await page.goto('/management/dashboard');
  await expect(page.getByRole('alert')).toContainText('không có quyền');
});

test('customer cannot access management routes or exports', async ({ page }) => {
  await login(page, 'CUSTOMER');
  await expect(page.getByRole('heading', { name: 'Không đủ quyền truy cập' })).toBeVisible();
  expect((await page.request.get('/api/v1/operations/bookings/')).status()).toBe(403);
  expect((await page.request.get('/api/v1/operations/reports/')).status()).toBe(403);
});
