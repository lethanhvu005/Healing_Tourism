import { test, expect, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import path from 'node:path';

function helper(module: string, ...args: string[]) {
  const backend = path.resolve('../backend');
  const python = process.platform === 'win32' ? path.join(backend, '.venv/Scripts/python.exe') : 'python';
  return JSON.parse(execFileSync(python, ['-m', `tests.${module}`, ...args], { cwd: backend, env: process.env, encoding: 'utf8' }));
}
async function login(page: Page, data: { email: string }, admin = false) {
  await page.goto('/login');
  await page.getByLabel('Email', { exact: true }).fill(data.email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill('SyntheticOperations!2098');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  if (admin) {
    await expect(page.getByLabel('Mã xác thực MFA')).toBeVisible();
    await page.getByLabel('Mã xác thực MFA').fill(helper('browser_operations', 'otp', data.email).code);
    await page.getByRole('button', { name: 'Xác minh và tiếp tục' }).click();
  }
  await expect(page).not.toHaveURL(/\/login/);
}

test('CMS admin -> DB -> public HTML, draft privacy and escaped rich text', async ({ page }) => {
  const account = helper('browser_operations', 'ADMIN');
  await login(page, account, true);
  await page.goto('/admin/content/contententry/add/');
  const slug = `cms-e2e-${crypto.randomUUID()}`;
  await page.locator('#id_kind').selectOption('POST');
  await page.locator('#id_title').fill('Synthetic CMS journey');
  await page.locator('#id_summary').fill('Persisted CMS summary');
  await page.locator('#id_slug').focus();
  await page.locator('#id_slug').press('ControlOrMeta+A');
  await page.locator('#id_slug').press('Backspace');
  await page.locator('#id_slug').fill(slug);
  await page.locator('#id_slug').press('Tab');
  await expect(page.locator('#id_slug')).toHaveValue(slug);
  await page.locator('#id_blocks').fill(JSON.stringify([{ type: 'paragraph', text: '<img src=x onerror=alert(1)> This stays text.' }]));
  await page.locator('#id_status').selectOption('DRAFT');
  await page.locator('input[name="_save"]').click();
  await expect(page.locator('.success')).toBeVisible();
  expect((await page.request.get(`/api/v1/content/entries/${slug}/`)).status()).toBe(404);
  await page.getByRole('link', { name: slug, exact: true }).click();
  await page.locator('#id_status').selectOption('PUBLISHED');
  await page.locator('input[name="_save"]').click();
  await expect(page.locator('.success')).toBeVisible();
  const response = await page.goto(`/blog/${slug}`);
  expect(response?.status()).toBe(200);
  await expect(page.getByRole('heading', { name: 'Synthetic CMS journey', exact: true })).toBeVisible();
  await expect(page.locator('.cms-body')).toContainText('<img src=x onerror=alert(1)>');
  await expect(page.locator('.cms-body img')).toHaveCount(0);
  await page.reload();
  await expect(page.getByText('Persisted CMS summary', { exact: true })).toBeVisible();
  expect((await page.request.get('/sitemap.xml')).ok()).toBeTruthy();
  await page.goto('/blog/unknown-cms-slug');
  await expect(page.getByText('Không tìm thấy bài viết đã xuất bản.')).toBeVisible();
});

test('completed booking review and image remain private until moderator approval', async ({ page, browser }) => {
  const account = helper('browser_operations', 'CUSTOMER');
  const tour = helper('browser_community', 'completed', account.bookingId);
  await login(page, account);
  await page.goto(`/my-bookings/${account.bookingId}`);
  await page.getByLabel('Nhận xét', { exact: true }).fill(`Synthetic review ${account.bookingCode}`);
  const png = await page.evaluate(() => { const canvas = document.createElement('canvas'); canvas.width = canvas.height = 8; canvas.getContext('2d')!.fillRect(0,0,8,8); return canvas.toDataURL().split(',')[1]; });
  await page.getByLabel('Ảnh đánh giá (tối đa 3 ảnh, mỗi ảnh 5 MB)').setInputFiles({ name: 'trip.png', mimeType: 'image/png', buffer: Buffer.from(png, 'base64') });
  await page.getByRole('button', { name: 'Gửi đánh giá', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'đang chờ kiểm duyệt' })).toBeVisible();
  const before = await (await page.request.get(`/api/v1/content/reviews/tour/${tour.slug}/?pageSize=50`)).json();
  expect(before.data.some((r: { comment: string }) => r.comment.includes(account.bookingCode))).toBe(false);
  const adminContext = await browser.newContext(); const adminPage = await adminContext.newPage();
  await login(adminPage, helper('browser_operations', 'ADMIN'), true);
  await adminPage.goto('/admin/content/review/');
  // Filter the exact fixture through its related booking using the admin's search field.
  await adminPage.locator('#searchbar').fill(account.bookingCode);
  await adminPage.locator('#changelist-search input[type="submit"]').click();
  await adminPage.locator('#result_list tbody tr th a').first().click();
  await adminPage.locator('#id_status').selectOption('PUBLISHED');
  await adminPage.locator('input[name="_save"]').click();
  await expect(adminPage.locator('.success')).toBeVisible();
  await page.goto(`/tours/${tour.slug}`);
  const review = page.locator('article').filter({ hasText: `Synthetic review ${account.bookingCode}` });
  await expect(review.getByText('5/5 · Đã tham gia', { exact: true })).toBeVisible();
  await expect(review.getByAltText('Ảnh của người đánh giá')).toBeVisible();
  await review.getByLabel('Lý do báo cáo').fill('Synthetic moderation request');
  await review.getByRole('button', { name: 'Báo cáo đánh giá' }).click();
  await expect(page.getByRole('status')).toContainText('ghi nhận báo cáo');
  await adminContext.close();
});

test('customer support thread, staff reply, inbox ownership and mobile layout', async ({ page, browser }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const account = helper('browser_operations', 'CUSTOMER'); await login(page, account);
  await page.goto('/support');
  await page.getByLabel('Email liên hệ').fill(account.email);
  await page.getByLabel('Tiêu đề', { exact: true }).fill('Synthetic customer support');
  await page.getByLabel('Nội dung yêu cầu').fill('Please confirm this saved support request.');
  await page.getByRole('button', { name: 'Gửi yêu cầu', exact: true }).click();
  await expect(page).toHaveURL(/\/support\/[0-9a-f-]+$/);
  await expect(page.getByText('Please confirm this saved support request.', { exact: true })).toBeVisible();
  const ticketPath = new URL(page.url()).pathname;
  const staffContext = await browser.newContext(); const staffPage = await staffContext.newPage();
  await login(staffPage, helper('browser_operations', 'STAFF'));
  await staffPage.goto(ticketPath);
  await staffPage.getByLabel('Phản hồi hỗ trợ').fill('Synthetic operator response');
  await staffPage.getByLabel('Trạng thái yêu cầu').selectOption('IN_PROGRESS');
  await staffPage.getByRole('button', { name: 'Gửi phản hồi', exact: true }).click();
  await expect(staffPage.getByText('Synthetic operator response', { exact: true })).toBeVisible();
  await page.reload(); await expect(page.getByText('Synthetic operator response', { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({ path: 'test-results/support-mobile.png', fullPage: true });
  await page.goto('/inbox');
  await expect(page.getByRole('heading', { name: 'Yêu cầu hỗ trợ có cập nhật', exact: true })).toBeVisible();
  await staffContext.close();
});

test('newsletter explicit consent, delivered confirmation and unsubscribe persist', async ({ page }) => {
  const email = `newsletter-e2e-${crypto.randomUUID()}@example.test`;
  await page.goto('/newsletter');
  await page.getByLabel('Email bản tin').fill(email);
  await page.getByLabel('Tôi đồng ý nhận bản tin').check();
  await page.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Yêu cầu đã được lưu');
  const delivered = helper('browser_community', 'newsletter', email);
  expect(delivered.status).toBe('PENDING');
  const link = new URL(delivered.link);
  await page.goto(link.pathname + link.hash);
  await page.getByRole('button', { name: 'Xác nhận', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Đã xác nhận nhận bản tin.');
  const active = helper('browser_community', 'newsletter', email);
  expect(active.status).toBe('ACTIVE');
  const unsubscribe = new URL(active.link);
  await page.goto(unsubscribe.pathname + unsubscribe.hash);
  await page.getByRole('button', { name: 'Hủy đăng ký bản tin', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Đã hủy đăng ký bản tin.');
});
