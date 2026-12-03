import { expect, test, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import path from 'node:path';

function fixture(mode: 'PARTNER' | 'CUSTOMER') {
  const backend = path.resolve('../backend');
  const python = process.platform === 'win32' ? path.join(backend, '.venv/Scripts/python.exe') : 'python';
  return JSON.parse(execFileSync(python, ['-m', 'tests.browser_partner', mode], { cwd: backend, encoding: 'utf8', env: process.env }));
}

async function login(page: Page, email: string) {
  await page.goto('/login?next=/partner');
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill('SyntheticPartner!2098');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  await expect(page).toHaveURL(/^https?:\/\/[^/]+\/partner$/);
}

test('partner portal lifecycle, draft submission and cross-tenant isolation (TC-11)', async ({ page }) => {
  const data = fixture('PARTNER');
  await login(page, data.email);
  await expect(page.getByRole('heading', { name: 'Tổng quan', exact: true })).toBeVisible();
  expect((await page.request.get(`/api/v1/partner/tours/${data.partnerBTourId}/`)).status()).toBe(403);

  await page.getByRole('link', { name: 'Tour & Lịch khởi hành', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Tour & Lịch khởi hành', exact: true })).toBeVisible();
  const title = `Tour Đối Tác E2E ${Date.now()}`;
  const destSelect = page.getByLabel('Điểm đến');
  const firstDest = await destSelect.locator('option').nth(1).getAttribute('value');
  await destSelect.selectOption(firstDest || '');
  await page.getByLabel('Tên tour').fill(title);
  await page.getByLabel('Giá cơ bản (VND)').fill('1950000');
  await page.getByRole('button', { name: 'Tạo tour nháp', exact: true }).click();
  await expect(page.getByRole('cell', { name: title })).toBeVisible();
  await page.getByRole('button', { name: 'Gửi duyệt', exact: true }).first().click();
  await expect(page.getByRole('cell', { name: 'PENDING_REVIEW' })).toBeVisible();
});

test('customer cannot access partner portal routes or APIs', async ({ page }) => {
  const data = fixture('CUSTOMER');
  await login(page, data.email);
  await expect(page.getByRole('heading', { name: 'Không đủ quyền truy cập' })).toBeVisible();
  expect((await page.request.get('/api/v1/partner/tours/')).status()).toBe(403);
});
