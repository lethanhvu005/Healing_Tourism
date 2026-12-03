import { expect, test } from '@playwright/test';

test('tour data loads before the application script and is reused once', async ({ page }) => {
  let releaseScript!: () => void;
  const scriptGate = new Promise<void>(resolve => { releaseScript = resolve; });
  let tourRequests = 0;
  page.on('request', request => {
    if (new URL(request.url()).pathname === '/api/v1/catalog/tours/') tourRequests++;
  });
  await page.route(/\/assets\/index-[^/]+\.js$/, async route => {
    await scriptGate;
    await route.continue();
  });
  try {
    const earlyTours = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/catalog/tours/');
    await page.goto('/', { waitUntil: 'commit' });
    const rows = (await (await earlyTours).json()).data;
    expect(rows.length).toBeGreaterThan(0);
    await expect(page.locator('.tilt-card')).toHaveCount(0);
    releaseScript();
    await expect(page.locator('.tilt-card')).toHaveCount(rows.length);
    expect(tourRequests).toBe(1);
  } finally {
    releaseScript();
  }
});

test('the current original stays visible while the next slide image loads', async ({ page, request }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const tours = (await (await request.get('/api/v1/catalog/tours/?pageSize=6')).json()).data;
  const nextImage = tours[1].coverImage?.url || tours[1].destination.heroImageUrl;
  let releaseImage!: () => void;
  const imageGate = new Promise<void>(resolve => { releaseImage = resolve; });
  await page.route(url => url.pathname === new URL(nextImage, 'http://localhost').pathname, async route => {
    await imageGate;
    await route.continue();
  });
  try {
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    await expect(page.locator('.ht-feature-card')).toBeVisible();
    const active = page.locator('.ht-hero-slide.is-active');
    await expect.poll(() => active.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth > 0)).toBe(true);
    const originalSource = await active.getAttribute('src');
    await page.getByRole('button', { name: 'Hành trình tiếp theo', exact: true }).click();
    await expect(page.locator('.ht-card-title')).toHaveText(tours[1].title);
    await expect(active).toHaveAttribute('src', originalSource!);
    releaseImage();
    await expect(active).toHaveAttribute('src', new URL(nextImage, page.url()).href);
    await expect.poll(() => active.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth > 0)).toBe(true);
  } finally {
    releaseImage();
  }
});

test('the DB hero renders while the tour listing is still pending', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  let releaseListing!: () => void;
  const listingGate = new Promise<void>(resolve => { releaseListing = resolve; });
  await page.route(/\/api\/v1\/catalog\/tours\/\?/, async route => {
    await listingGate;
    await route.continue();
  });
  try {
    await page.goto('/', { waitUntil: 'domcontentloaded' });
    const preview = page.locator('.ht-hero-preview');
    await expect(preview).toBeVisible();
    await expect.poll(() => preview.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth > 0)).toBe(true);
    await expect(page.locator('.ht-feature-card')).toHaveCount(0);
    await expect(page.locator('#destinations-grid')).toHaveAttribute('aria-busy', 'true');
    await expect(page.locator('.catalog-skeleton')).toHaveCount(6);
    await expect(page.getByText('Chưa có hành trình phù hợp.', { exact: true })).toHaveCount(0);
    releaseListing();
    await expect(page.locator('.ht-feature-card')).toBeVisible();
    await expect(preview).toHaveCount(0);
    await expect(page.locator('.catalog-skeleton')).toHaveCount(0);
  } finally {
    releaseListing();
  }
});

test('home preloads the first hero and defers unused slides and routes', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const requests: string[] = [];
  page.on('request', request => requests.push(request.url()));
  await page.goto('/');
  const active = page.locator('.ht-hero-slide.is-active');
  await expect(active).toHaveAttribute('fetchpriority', 'high');
  await expect.poll(() => active.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth > 0)).toBe(true);
  expect(await page.locator('.ht-hero-slide:not(.is-active)[src]').count()).toBe(0);
  const initialSource = await active.getAttribute('src');
  expect(new URL(initialSource!).searchParams.has('width')).toBe(false);
  const preload = await page.locator('link[rel="preload"][as="image"]').getAttribute('href');
  expect(new URL(preload!, page.url()).href).toBe(initialSource);
  expect(requests.some(url => /fonts\.(googleapis|gstatic)\.com/.test(url))).toBe(false);
  expect(requests.some(url => /(?:OperationsPage|PartnerPortalPage|CheckoutPage)[.-]/.test(url))).toBe(false);

  await page.getByRole('button', { name: 'Hành trình tiếp theo', exact: true }).click();
  await expect(active).not.toHaveAttribute('src', initialSource!);
  await expect.poll(() => active.evaluate((image: HTMLImageElement) => image.complete && image.naturalWidth > 0)).toBe(true);
  await expect(page.locator('.ht-hero-slide[src]')).toHaveCount(2);
  await expect(page.locator('#destinations img').first()).toHaveAttribute('loading', 'lazy');
});
