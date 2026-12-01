import { expect, test, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import path from 'node:path';

const password = 'SyntheticAccount!2098';
async function register(page: Page) {
  const email = `account-e2e-${crypto.randomUUID()}@example.test`;
  await page.goto('/register');
  await page.getByLabel('Họ và tên').fill('Synthetic Account');
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByLabel('Mật khẩu (tối thiểu 8 ký tự)').fill(password);
  await page.getByRole('button', { name: 'Đăng ký', exact: true }).click();
  await expect(page).not.toHaveURL(/\/register/);
  return email;
}

function deliveredLink(email: string) {
  const backend = path.resolve('../backend');
  const python = process.platform === 'win32' ? path.join(backend, '.venv/Scripts/python.exe') : 'python';
  const result = JSON.parse(execFileSync(python, ['-m', 'tests.browser_mail', email], { cwd: backend, encoding: 'utf8', env: process.env }));
  const link = new URL(result.link);
  return link.pathname + link.hash;
}

test('DB profile, avatar, delivered one-time email links, password recovery and account deletion', async ({ page }) => {
  const email = await register(page);
  await page.goto('/profile');
  await page.getByLabel('Họ và tên', { exact: true }).fill('Persisted Synthetic Owner');
  await page.getByLabel('Số điện thoại', { exact: true }).fill('0900000001');
  await page.getByLabel('Nhận ưu đãi qua email').check();
  await page.getByRole('button', { name: 'Lưu hồ sơ', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Đã lưu hồ sơ.');
  const png = await page.evaluate(() => { const c = document.createElement('canvas'); c.width = c.height = 8; c.getContext('2d')!.fillRect(0, 0, 8, 8); return c.toDataURL().split(',')[1]; });
  await page.getByLabel('Ảnh đại diện (JPEG/PNG, tối đa 2 MB)').setInputFiles({ name: 'synthetic.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') });
  await expect(page.getByRole('status')).toHaveText('Đã lưu ảnh đại diện.');
  await page.reload();
  await expect(page.getByLabel('Họ và tên', { exact: true })).toHaveValue('Persisted Synthetic Owner');
  await expect(page.getByLabel('Nhận ưu đãi qua email')).toBeChecked();
  await expect(page.getByAltText('Ảnh đại diện của bạn')).toBeVisible();
  await page.getByRole('button', { name: 'Gửi email xác minh' }).click();
  await expect(page.getByRole('status')).toContainText('Nếu tài khoản phù hợp');
  await page.goto(deliveredLink(email));
  await page.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await expect(page.getByRole('status')).toHaveText('Đã xác minh email.');
  await page.goto('/forgot-password');
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByRole('button', { name: 'Gửi hướng dẫn' }).click();
  await expect(page.getByRole('status')).toContainText('Nếu tài khoản phù hợp');
  const reset = deliveredLink(email);
  await page.goto(reset);
  await page.getByLabel('Mật khẩu mới').fill('ChangedSynthetic!2098');
  await page.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Đã đổi mật khẩu');
  await page.goto('/login');
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill('ChangedSynthetic!2098');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  await expect(page).not.toHaveURL(/\/login/);
  await page.goto('/profile');
  await expect(page.getByText(/Đã xác minh email/)).toBeVisible();
  await page.getByLabel('Mật khẩu xác nhận xóa').fill('ChangedSynthetic!2098');
  await page.getByLabel('Tôi hiểu và muốn xóa tài khoản.').check();
  await page.getByRole('button', { name: 'Xóa tài khoản', exact: true }).click();
  await expect(page).toHaveURL(/\/login$/);
  expect((await page.request.get('/api/v1/auth/me/')).status()).toBe(401);
});

test('profile settings fit mobile and generic recovery does not disclose missing accounts', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await register(page);
  await page.goto('/profile');
  await expect(page.getByRole('heading', { name: 'Quyền riêng tư' })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.goto('/forgot-password');
  await page.getByLabel('Email', { exact: true }).fill('missing-synthetic@example.test');
  await page.getByRole('button', { name: 'Gửi hướng dẫn' }).click();
  await expect(page.getByRole('status')).toContainText('Nếu tài khoản phù hợp');
});
