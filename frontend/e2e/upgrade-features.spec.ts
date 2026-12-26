import { expect, test, type Page } from '@playwright/test';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const ARTIFACT_DIR =
  process.env.UPGRADE_SCREENSHOT_DIR ||
  (process.env.CI
    ? path.resolve('test-results')
    : 'C:/Users/admin/.gemini/antigravity/brain/4a2489c5-24dd-4ee6-aa23-8cb20146e55f');

function screenshotPath(filename: string) {
  fs.mkdirSync(ARTIFACT_DIR, { recursive: true });
  return path.join(ARTIFACT_DIR, filename);
}

function createSyntheticCustomer(): { email: string } {
  const backend = path.resolve('../backend');
  const python = process.platform === 'win32' ? path.join(backend, '.venv/Scripts/python.exe') : 'python';
  return JSON.parse(
    execFileSync(python, ['-m', 'tests.browser_operations', 'CUSTOMER'], {
      cwd: backend,
      env: process.env,
      encoding: 'utf8',
    }),
  );
}

async function loginAsCustomer(page: Page, email: string) {
  await page.goto('/login');
  await page.getByLabel('Email', { exact: true }).fill(email);
  await page.getByLabel('Mật khẩu', { exact: true }).fill('SyntheticOperations!2098');
  await page.getByRole('button', { name: 'Đăng nhập', exact: true }).click();
  await expect(page).not.toHaveURL(/\/login/);
}

async function makeSyntheticPngBuffer(page: Page, fill = '#2e6f40'): Promise<Buffer> {
  const base64 = await page.evaluate((color) => {
    const canvas = document.createElement('canvas');
    canvas.width = 48;
    canvas.height = 48;
    const ctx = canvas.getContext('2d')!;
    ctx.fillStyle = color;
    ctx.fillRect(0, 0, 48, 48);
    ctx.fillStyle = '#c8f169';
    ctx.fillRect(10, 10, 28, 28);
    return canvas.toDataURL('image/png').split(',')[1];
  }, fill);
  return Buffer.from(base64, 'base64');
}

test.describe('Upgrade Features E2E (Header, Sidebar Filter, Search, Guides, Community)', () => {
  test('new 3-zone header non-overlap on Home, permanent search bar, and mobile 5-link menu', async ({ page }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    // 1. Desktop 1440x900 Homepage — verify 3-zone header (Logo | S-Notch Nav | Search + Account) zero overlap
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/');
    const heroImg = page.locator('.ht-hero-slide.is-active');
    await expect(heroImg).toBeVisible();
    await expect.poll(() => heroImg.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);

    const homeNav = page.getByRole('navigation', { name: 'Điều hướng chính' });
    await expect(homeNav).toBeVisible();
    await expect(homeNav.getByRole('link', { name: 'Trang chủ', exact: true })).toBeVisible();
    await expect(homeNav.getByRole('link', { name: 'Điểm đến', exact: true })).toBeVisible();
    await expect(homeNav.getByRole('link', { name: 'Khám phá tour', exact: true })).toBeVisible();
    await expect(homeNav.getByRole('link', { name: 'Trải nghiệm', exact: true })).toHaveAttribute('href', '/experiences');
    await expect(homeNav.getByRole('link', { name: 'Hướng dẫn viên', exact: true })).toHaveAttribute('href', '/guides');
    await expect(homeNav.getByRole('link', { name: 'Khám phá', exact: true })).toHaveCount(0);
    await expect(page.locator('header input.ht-search-input')).toBeVisible();

    const logoBox = await page.locator('header.ht-top-header .ht-brand-logo').boundingBox();
    const navBox = await page.locator('header.ht-top-header .ht-nav-notch-wrapper').boundingBox();
    const toolsBox = await page.locator('header.ht-top-header .ht-hero-tools').boundingBox();
    expect(logoBox).not.toBeNull();
    expect(navBox).not.toBeNull();
    expect(toolsBox).not.toBeNull();
    // Strict non-overlap across all 3 header zones on 1440px desktop
    expect(logoBox!.x + logoBox!.width).toBeLessThanOrEqual(navBox!.x + 1);
    expect(navBox!.x + navBox!.width).toBeLessThanOrEqual(toolsBox!.x + 1);
    expect(toolsBox!.x + toolsBox!.width).toBeLessThanOrEqual(1441);
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);

    // Wait for entrance animations to settle before screenshot
    await page.waitForTimeout(700);
    await page.screenshot({ path: screenshotPath('screenshot-home-header-desktop.png') });

    // 2. Desktop 1440x900 Solid Header (/tours)
    await page.goto('/tours');
    const solidNav = page.getByRole('navigation', { name: 'Điều hướng chính' });
    await expect(solidNav).toBeVisible();
    await expect(solidNav.getByRole('link', { name: 'Khám phá', exact: true })).toHaveCount(0);
    await expect(page.locator('header input.ht-search-input')).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);

    // 3. Mobile 390x844 — tapping Menu ☰ reveals all 5 nav links cleanly with zero horizontal overflow
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/tours');
    await expect(page.locator('.tour-card').first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);

    await page.getByRole('button', { name: /Menu/ }).click();
    const mobileNav = page.getByRole('navigation', { name: 'Điều hướng chính' });
    for (const label of ['Trang chủ', 'Điểm đến', 'Khám phá tour', 'Trải nghiệm', 'Hướng dẫn viên']) {
      await expect(mobileNav.getByRole('link', { name: label, exact: true })).toBeVisible();
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
    expect(errors).toEqual([]);
  });

  test('/tours 2-column sticky sidebar, click-only URL filters, chips, reset, and mobile drawer inside viewport', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/tours');

    const sidebar = page.locator('#tours-filter-sidebar');
    const main = page.locator('.tours-main');
    await expect(sidebar).toBeVisible();
    await expect(page.locator('.tour-card').first()).toBeVisible();

    // Verify 2-column desktop layout (sidebar on left, tour list on right)
    const sidebarBox = await sidebar.boundingBox();
    const mainBox = await main.boundingBox();
    expect(sidebarBox).not.toBeNull();
    expect(mainBox).not.toBeNull();
    expect(sidebarBox!.x).toBeLessThan(mainBox!.x);
    expect(sidebarBox!.width).toBeGreaterThanOrEqual(240);

    const initialCount = await page.locator('.tour-card').count();
    expect(initialCount).toBeGreaterThan(1);

    // Click-only filter in sidebar -> updates URL + active chip
    const easyCheckbox = sidebar.getByLabel('Nhẹ nhàng', { exact: true });
    await easyCheckbox.click();
    await expect(easyCheckbox).toBeChecked();
    await expect(page).toHaveURL(/fitnessLevel=EASY/);
    await expect(page.locator('.active-chips-bar .filter-chip')).toContainText('Độ khó: Nhẹ nhàng');
    await expect(page.locator('.clear-all-chips-btn')).toBeVisible();
    await expect(page.locator('.tour-card').first()).toBeVisible();

    // Wait for card entrance animation to finish at full opacity before capturing screenshot
    await expect
      .poll(() =>
        page.locator('.tour-card').evaluateAll((els) =>
          els.length > 0 && els.every((el) => parseFloat(getComputedStyle(el).opacity) >= 0.99),
        ),
      )
      .toBe(true);
    await sidebar.evaluate((el) => {
      el.scrollTop = 0;
    });
    await page.screenshot({ path: screenshotPath('screenshot-tours-sidebar-desktop.png') });

    // Reload preserves URL filter, checked state, and chips
    await page.reload();
    await expect(page).toHaveURL(/fitnessLevel=EASY/);
    await expect(sidebar.getByLabel('Nhẹ nhàng', { exact: true })).toBeChecked();
    await expect(page.locator('.active-chips-bar .filter-chip')).toContainText('Độ khó: Nhẹ nhàng');

    // Reset all filters restores full list
    await page.locator('.clear-all-chips-btn').click();
    await expect(page).not.toHaveURL(/fitnessLevel=/);
    await expect(page.locator('.active-chips-bar')).toHaveCount(0);
    await expect(page.locator('.tour-card')).toHaveCount(initialCount);

    // Mobile 390x844 drawer behavior — verify drawer sits INSIDE the viewport (boundingBox.y < 844)
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/tours');
    await expect(page.locator('.tour-card').first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);

    const filterBtn = page.locator('.tours-mobile-filter-btn');
    await expect(filterBtn).toBeVisible();
    await filterBtn.click();
    await expect(sidebar).toHaveClass(/is-drawer-open/);
    await expect(sidebar.getByRole('heading', { name: 'Bộ lọc hành trình' })).toBeVisible();
    await page.waitForTimeout(450);

    const drawerBox = await sidebar.boundingBox();
    expect(drawerBox).not.toBeNull();
    expect(drawerBox!.y).toBeGreaterThanOrEqual(0);
    expect(drawerBox!.y).toBeLessThan(844);
    expect(drawerBox!.y + drawerBox!.height).toBeLessThanOrEqual(846);
    expect(drawerBox!.height).toBeGreaterThan(200);

    await page.screenshot({ path: screenshotPath('screenshot-mobile-header-drawer.png') });

    await sidebar.getByRole('button', { name: 'Đóng bộ lọc' }).click();
    await expect(sidebar).not.toHaveClass(/is-drawer-open/);
  });

  test('/search?q=da%20lat diacritic-insensitive search displays all 4 real DB result groups', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/search?q=da%20lat');

    await expect(page.getByRole('heading', { level: 1 })).toContainText('da lat');
    await expect(page.locator('section[aria-label="Tour du lịch"]')).toContainText('Hồ Tuyền Lâm');
    await expect(page.locator('section[aria-label="Điểm đến"]')).toContainText('Hồ Tuyền Lâm');
    await expect(page.locator('section[aria-label="Hướng dẫn viên"]')).toContainText('Nguyễn Minh An');
    await expect(page.locator('section[aria-label="Bài viết trải nghiệm"]')).toContainText('Hồ Tuyền Lâm');
  });

  test('/guides Editorial Hero, /guides/:slug privacy, /tours/:slug departure guides, and /guides/me self-service upload', async ({ page, request }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/guides');

    // Single full-bleed Editorial Hero image from DB & CTA (no second portrait box)
    const hero = page.locator('.guides-editorial-hero');
    await expect(hero).toBeVisible();
    const heroBg = hero.locator('.guides-hero-bg');
    await expect(heroBg).toBeVisible();
    await expect.poll(() => heroBg.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);
    await expect(hero.locator('.guides-hero-portrait')).toHaveCount(0);
    await expect(hero.getByRole('link', { name: /Đăng ảnh & Hướng dẫn của bạn/ })).toBeVisible();

    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Hướng dẫn viên Healing Tourism');
    await expect(page.locator('.guide-card').filter({ hasText: 'Nguyễn Minh An' })).toBeVisible();

    // Wait for animations to complete before capturing Editorial Hero + Guide Directory
    await expect
      .poll(() =>
        page.locator('.guide-card').evaluateAll((els) =>
          els.length >= 3 && els.every((el) => parseFloat(getComputedStyle(el).opacity) >= 0.99),
        ),
      )
      .toBe(true);
    await page.screenshot({ path: screenshotPath('screenshot-guides-directory.png'), fullPage: true });

    // Navigate to guide detail page & assert privacy (no private phone/ID/cert)
    const minhanCard = page.locator('.guide-card').filter({ hasText: 'Nguyễn Minh An' });
    await minhanCard.getByRole('link', { name: 'Xem hồ sơ' }).click();
    await expect(page).toHaveURL(/\/guides\/nguyen-minh-an-demo$/);
    await expect(page.getByRole('heading', { level: 1 })).toHaveText('Nguyễn Minh An');
    await expect(page.locator('section[aria-label="Chứng chỉ công khai"]')).toContainText('Chứng chỉ Hướng dẫn viên Quốc tế');
    await expect(page.locator('section[aria-label="Lịch trình sắp dẫn"]')).toContainText('Hồ Tuyền Lâm');

    const pageText = await page.locator('body').innerText();
    expect(pageText).not.toContain('0909000111');
    expect(pageText).not.toContain('079090000111');
    expect(pageText).not.toContain('Hồ sơ kiểm tra sức khỏe nội bộ');

    const guideApiRes = await request.get('/api/v1/guides/nguyen-minh-an-demo/');
    expect(guideApiRes.status()).toBe(200);
    const guidePayloadText = JSON.stringify(await guideApiRes.json());
    expect(guidePayloadText).not.toContain('privatePhone');
    expect(guidePayloadText).not.toContain('private_phone');
    expect(guidePayloadText).not.toContain('privateIdNumber');
    expect(guidePayloadText).not.toContain('private_id_number');
    expect(guidePayloadText).not.toContain('0909000111');
    expect(guidePayloadText).not.toContain('079090000111');
    expect(guidePayloadText).not.toContain('Hồ sơ kiểm tra sức khỏe nội bộ');

    // Tour detail page shows assigned "Người dẫn đoàn" dynamically from DB
    await page.goto('/tours/tam-rung-ho-tuyen-lam-3n2d');
    const guidesSection = page.locator('section[aria-label="Người dẫn đoàn"]');
    await expect(guidesSection).toBeVisible();
    await expect(guidesSection).not.toContainText('Người dẫn đoàn đang được cập nhật');
    const guideLink = guidesSection.locator('a[href^="/guides/"]').first();
    await expect(guideLink).toBeVisible();

    // Logged-in guide self-service: CTA -> /guides/me -> create profile -> upload real PNG avatar -> persists across reload
    const guideUser = createSyntheticCustomer();
    await loginAsCustomer(page, guideUser.email);
    await page.goto('/guides');
    await page.locator('.guides-editorial-hero').getByRole('link', { name: /Đăng ảnh & Hướng dẫn của bạn/ }).click();
    await expect(page).toHaveURL(/\/guides\/me$/);

    const selfName = `Hùng Sơn E2E ${Date.now()}`;
    await page.getByLabel('Họ và tên hiển thị').fill(selfName);
    await page.getByLabel('Chức danh / Vai trò').fill('Hướng dẫn viên Tắm rừng & Sinh thái');
    await page.getByLabel('Giới thiệu ngắn').fill('Đồng hành chậm rãi cùng thiên nhiên Tây Nguyên.');
    await page.getByLabel('Cẩm nang & Hướng dẫn chia sẻ cho khách').fill('Mang giày bám tốt, áo khoác mỏng và bình nước tái sử dụng.');
    await page.getByLabel('Khu vực hoạt động (phân cách dấu phẩy)').fill('Đà Lạt, Lâm Đồng');
    await page.getByRole('button', { name: 'Tạo hồ sơ hướng dẫn viên' }).click();
    await expect(page.getByRole('status').filter({ hasText: 'Đã lưu hồ sơ & cẩm nang hướng dẫn viên thành công.' })).toBeVisible();

    const pngBuf = await makeSyntheticPngBuffer(page, '#1f4d36');
    const uploadResPromise = page.waitForResponse(
      (res) => res.url().includes('/api/v1/guides/me/images/') && res.request().method() === 'POST',
    );
    await page.locator('#upload-guide-avatar').setInputFiles({
      name: 'guide-portrait.png',
      mimeType: 'image/png',
      buffer: pngBuf,
    });
    const uploadRes = await uploadResPromise;
    expect(uploadRes.status()).toBe(201);
    await expect(page.getByRole('status').filter({ hasText: 'Đã tải ảnh lên hồ sơ hướng dẫn viên.' })).toBeVisible();

    const avatarImg = page.locator('section[aria-label="Quản lý hình ảnh hướng dẫn viên"] img[src*="/api/v1/guides/images/"]').first();
    await expect(avatarImg).toBeVisible();
    await expect.poll(() => avatarImg.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);

    // Reload verifies persistence in PostgreSQL
    await page.reload();
    await expect(page.getByLabel('Họ và tên hiển thị')).toHaveValue(selfName);
    await expect(page.locator('section[aria-label="Quản lý hình ảnh hướng dẫn viên"] img[src*="/api/v1/guides/images/"]').first()).toBeVisible();
  });

  test('/experiences DB post & comment photos, login, dropdown, comment with photo -> DB reload, create post -> /my-posts, logout', async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto('/experiences');

    await expect(page.getByRole('heading', { level: 1 })).toContainText('Trải nghiệm');
    const dalatPost = page.locator('.post-card').filter({ hasText: 'Buổi sáng sương mù dịu nhẹ bên Hồ Tuyền Lâm' });
    await expect(dalatPost).toBeVisible();

    // Verify seeded post images load from PostgreSQL (/api/v1/community/images/...)
    const postImg = dalatPost.locator('.post-gallery img[src*="/api/v1/community/images/"]').first();
    await expect(postImg).toBeVisible();
    await expect.poll(() => postImg.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);

    // Expand comments and verify seeded comment photo loads from PostgreSQL (/api/v1/community/comment-images/...)
    await dalatPost.getByRole('button', { name: /bình luận/ }).click();
    const seededCommentImg = dalatPost.locator('.comment-gallery img[src*="/api/v1/community/comment-images/"]').first();
    await expect(seededCommentImg).toBeVisible();
    await expect.poll(() => seededCommentImg.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);

    await page.waitForTimeout(500);
    await page.screenshot({ path: screenshotPath('screenshot-experiences-community.png'), fullPage: true });

    // Login with synthetic customer account
    const account = createSyntheticCustomer();
    await loginAsCustomer(page, account.email);
    await page.goto('/experiences');

    // UserProfileDropdown open & Escape close
    const trigger = page.locator('header button.ht-user-trigger');
    await expect(trigger).toBeVisible();
    await expect(trigger).toHaveAttribute('aria-expanded', 'false');
    await trigger.click();
    await expect(trigger).toHaveAttribute('aria-expanded', 'true');
    const menu = page.getByRole('menu', { name: 'Menu tài khoản' });
    await expect(menu).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'Bài viết của tôi' })).toBeVisible();
    await expect(menu.getByRole('menuitem', { name: 'Bài viết đã lưu' })).toBeVisible();

    await page.keyboard.press('Escape');
    await expect(trigger).toHaveAttribute('aria-expanded', 'false');
    await expect(menu).toHaveCount(0);

    // Post a comment WITH an attached real PNG image and verify DB persistence across reload
    const targetPost = page.locator('.post-card').filter({ hasText: 'Buổi sáng sương mù dịu nhẹ bên Hồ Tuyền Lâm' });
    await targetPost.getByRole('button', { name: /bình luận/ }).click();
    const uniqueComment = `Bình luận kèm ảnh E2E ${Date.now()}`;
    await targetPost.getByLabel('Viết bình luận').fill(uniqueComment);
    const commentPng = await makeSyntheticPngBuffer(page, '#2a6f97');
    await targetPost.locator('input[type="file"]').setInputFiles({
      name: 'comment-photo.png',
      mimeType: 'image/png',
      buffer: commentPng,
    });
    const cmtResPromise = page.waitForResponse(
      (res) => res.url().includes('/comments/') && res.request().method() === 'POST',
    );
    await targetPost.getByRole('button', { name: 'Gửi', exact: true }).click();
    const cmtRes = await cmtResPromise;
    expect(cmtRes.status()).toBe(201);

    const createdCommentItem = targetPost.locator('.comment-item').filter({ hasText: uniqueComment });
    await expect(createdCommentItem).toBeVisible();
    const createdCmtImg = createdCommentItem.locator('.comment-gallery img[src*="/api/v1/community/comment-images/"]').first();
    await expect(createdCmtImg).toBeVisible();
    await expect.poll(() => createdCmtImg.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);

    // Reload /experiences and verify comment + photo persisted in PostgreSQL
    await page.reload();
    const reloadedPost = page.locator('.post-card').filter({ hasText: 'Buổi sáng sương mù dịu nhẹ bên Hồ Tuyền Lâm' });
    await reloadedPost.getByRole('button', { name: /bình luận/ }).click();
    const persistedComment = reloadedPost.locator('.comment-item').filter({ hasText: uniqueComment });
    await expect(persistedComment).toBeVisible();
    await expect(persistedComment.locator('.comment-gallery img[src*="/api/v1/community/comment-images/"]').first()).toBeVisible();

    // Create a new community post and verify DB persistence in /my-posts
    const uniqueTitle = `Trải nghiệm E2E Đà Lạt ${Date.now()}`;
    await page.getByRole('button', { name: 'Thêm bài viết', exact: true }).click();
    const dialog = page.getByRole('dialog');
    await expect(dialog).toBeVisible();
    await dialog.getByLabel('Tiêu đề bài viết').fill(uniqueTitle);
    await dialog.getByLabel('Nội dung chia sẻ').fill('Không khí rừng thông buổi sáng rất dịu nhẹ và dễ chịu, kiểm chứng lưu DB PostgreSQL.');
    await dialog.getByLabel('Hashtag (phân cách bằng dấu phẩy)').fill('dalat, tamrung');

    const createResPromise = page.waitForResponse(
      (res) => res.url().includes('/api/v1/community/posts/') && res.request().method() === 'POST',
    );
    await dialog.getByRole('button', { name: 'Gửi duyệt & đăng bài' }).click();
    const createRes = await createResPromise;
    expect(createRes.status()).toBe(201);
    await expect(dialog).toHaveCount(0);

    // Navigate to /my-posts via UserProfileDropdown and verify persistence across reload
    await trigger.click();
    await page.getByRole('menu', { name: 'Menu tài khoản' }).getByRole('menuitem', { name: 'Bài viết của tôi' }).click();
    await expect(page).toHaveURL(/\/my-posts$/);
    await expect(page.locator('.post-card').filter({ hasText: uniqueTitle })).toBeVisible();
    await expect(page.locator('.post-card').filter({ hasText: uniqueTitle })).toContainText('Chờ duyệt');

    await page.reload();
    await expect(page.locator('.post-card').filter({ hasText: uniqueTitle })).toBeVisible();

    // Logout via UserProfileDropdown and verify session cleared
    await page.locator('header button.ht-user-trigger').click();
    await page.getByRole('menu', { name: 'Menu tài khoản' }).getByRole('menuitem', { name: 'Đăng xuất' }).click();
    await expect(page.locator('header').getByRole('link', { name: 'Đăng nhập', exact: true })).toBeVisible();
    expect((await page.request.get('/api/v1/auth/me/')).status()).toBe(401);
  });
});
