import { expect, test, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import path from 'node:path';

function fixture(...args: string[]) {
  const backend = path.resolve('../backend');
  const python = process.platform === 'win32' ? path.join(backend, '.venv/Scripts/python.exe') : 'python';
  return JSON.parse(execFileSync(python, ['-m', 'tests.browser_community_guide_owner', ...args], {
    cwd: backend, encoding: 'utf8', env: process.env,
  }));
}

async function login(page: Page, email: string, next = '/my-posts') {
  await page.goto(`/login?next=${next}`);
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill('SyntheticOwner!2098');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  if (email.startsWith('owner-e2e-admin-')) {
    await page.getByLabel('Mã xác thực MFA').fill(fixture('otp', email).code);
    await page.getByRole('button', { name: 'Xác minh và tiếp tục' }).click();
  }
  await expect(page).not.toHaveURL(/\/login/);
}

async function syntheticImage(page: Page, color: string) {
  return Buffer.from(await page.evaluate(fill => {
    const canvas = document.createElement('canvas');
    canvas.width = 600; canvas.height = 400;
    const ctx = canvas.getContext('2d')!;
    ctx.fillStyle = fill; ctx.fillRect(0, 0, 600, 400);
    ctx.fillStyle = '#cff28a'; ctx.fillRect(80, 120, 280, 100);
    return canvas.toDataURL('image/png').split(',')[1];
  }, color), 'base64');
}

test('image-only post persists original photo and awaits moderation; comments and image replies persist', async ({ page, browser }, testInfo) => {
  test.setTimeout(90_000);
  const data = fixture('setup');
  await login(page, data.customer.email);
  const photo = await syntheticImage(page, '#164a35');
  await page.getByRole('button', { name: 'Viết bài mới' }).click();
  const dialog = page.getByRole('dialog');
  await dialog.locator('#post-images-input').setInputFiles({ name: 'synthetic-post.png', mimeType: 'image/png', buffer: photo });
  const creating = page.waitForResponse(r => r.url().endsWith('/community/posts/') && r.request().method() === 'POST');
  await dialog.getByRole('button', { name: 'Gửi bài viết', exact: true }).click();
  const response = await creating;
  expect(response.status()).toBe(201);
  const payload = await response.json();
  const post = payload.data ?? payload;
  expect(fixture('post', post.id)).toMatchObject({ body: '', title: '', status: 'PENDING', imageCount: 1 });
  expect(await (await page.request.get(post.images[0].url)).body()).toEqual(photo);
  const guest = await browser.newContext();
  expect((await guest.request.get(new URL(post.images[0].url, page.url()).href)).status()).toBe(404);
  await guest.close();
  await expect(dialog).not.toBeVisible();
  await page.reload();
  const card = page.locator('article.post-card').filter({ hasText: data.post.title });
  await card.getByRole('button', { name: /bình luận/ }).click();
  await card.getByLabel('Viết bình luận', { exact: true }).fill('Synthetic browser comment persisted');
  const adding = page.waitForResponse(r => r.url().endsWith(`/posts/${data.post.id}/comments/`) && r.request().method() === 'POST');
  await card.getByRole('button', { name: 'Gửi', exact: true }).click();
  const commentResponse = await adding;
  expect(commentResponse.status()).toBe(201);
  const commentPayload = await commentResponse.json();
  const comment = commentPayload.data ?? commentPayload;
  expect(fixture('comment', comment.id)).toMatchObject({ body: 'Synthetic browser comment persisted', parentId: null });
  await card.locator('.comment-item').filter({ hasText: 'Synthetic browser comment persisted' }).getByRole('button', { name: 'Trả lời', exact: true }).click();
  await card.locator('input[type=file]').setInputFiles({ name: 'synthetic-reply.png', mimeType: 'image/png', buffer: photo });
  const replying = page.waitForResponse(r => r.url().endsWith(`/posts/${data.post.id}/comments/`) && r.request().method() === 'POST');
  await card.getByRole('button', { name: 'Gửi', exact: true }).click();
  const replyResponse = await replying;
  expect(replyResponse.status()).toBe(201);
  const replyPayload = await replyResponse.json();
  const reply = replyPayload.data ?? replyPayload;
  expect(fixture('comment', reply.id)).toMatchObject({ body: '', parentId: comment.id, imageCount: 1 });
  await page.reload();
  await card.getByRole('button', { name: /bình luận/ }).click();
  await expect(card.locator('.comment-replies img')).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('community-comments-mobile.png'), fullPage: true });
});

test('owner edits guide and uploads distinct original photos; public profile is responsive and guest cannot edit', async ({ page, browser }, testInfo) => {
  test.setTimeout(90_000);
  const data = fixture('setup');
  await page.setViewportSize({ width: 1440, height: 900 });
  await login(page, data.customer.email, '/guides/me');
  await page.getByLabel('Giới thiệu ngắn', { exact: true }).fill('Synthetic owner guide persisted introduction');
  await page.getByLabel('Cẩm nang & Hướng dẫn chia sẻ cho khách').fill('Synthetic guide handbook saved through API and PostgreSQL.');
  await page.getByRole('button', { name: 'Cập nhật hồ sơ & hướng dẫn' }).click();
  await expect(page.getByRole('status')).toContainText('Đã lưu hồ sơ');
  const photos = { AVATAR: await syntheticImage(page, '#365979'), COVER: await syntheticImage(page, '#183d30'), GALLERY: await syntheticImage(page, '#835b32') };
  for (const [kind, buffer] of Object.entries(photos)) {
    const uploading = page.waitForResponse(r => r.url().endsWith('/guides/me/images/') && r.request().method() === 'POST');
    await page.locator(`#upload-guide-${kind.toLowerCase()}`).setInputFiles({ name: `${kind}.png`, mimeType: 'image/png', buffer });
    expect((await uploading).status()).toBe(201);
    await expect(page.locator(`#upload-guide-${kind.toLowerCase()}`)).toBeEnabled();
  }
  const saved = fixture('guide', data.guide.id);
  expect(saved).toMatchObject({ shortBio: 'Synthetic owner guide persisted introduction', bio: 'Synthetic guide handbook saved through API and PostgreSQL.' });
  expect(saved.images).toHaveLength(3);
  for (const [kind, bytes] of Object.entries(photos)) {
    expect(saved.images).toContainEqual({ kind, sha256: createHash('sha256').update(bytes).digest('hex') });
  }
  await page.goto(`/guides/${data.guide.slug}`);
  await expect(page.getByRole('heading', { name: data.guide.fullName, exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Chỉnh sửa hồ sơ', exact: true })).toBeVisible();
  const context = await browser.newContext();
  const publicPage = await context.newPage();
  await publicPage.setViewportSize({ width: 1440, height: 900 });
  expect((await publicPage.goto(new URL(`/guides/${data.guide.slug}`, page.url()).href))?.status()).toBe(200);
  await expect(publicPage.getByRole('heading', { name: data.guide.fullName, exact: true })).toBeVisible();
  await expect(publicPage.getByRole('link', { name: 'Chỉnh sửa hồ sơ', exact: true })).toHaveCount(0);
  await expect.poll(() => publicPage.locator('.guide-story-hero img').evaluateAll(images => images.every(img => (img as HTMLImageElement).complete && (img as HTMLImageElement).naturalWidth > 0))).toBe(true);
  expect((await context.request.get(new URL('/api/v1/guides/me/', page.url()).href)).status()).toBe(401);
  const publicData = await (await context.request.get(new URL(`/api/v1/guides/${data.guide.slug}/`, page.url()).href)).text();
  expect(publicData).not.toContain('PRIVATE-SYNTHETIC-CONTACT');
  expect(await (await context.request.get(new URL(saved.avatarUrl, page.url()).href)).body()).toEqual(photos.AVATAR);
  await publicPage.screenshot({ path: testInfo.outputPath('guide-public-desktop.png'), fullPage: true });
  await publicPage.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => publicPage.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1)).toBe(true);
  await publicPage.screenshot({ path: testInfo.outputPath('guide-public-mobile.png'), fullPage: true });
  console.log(`Synthetic guide visual URL: ${publicPage.url()}`);
  await context.close();
});
