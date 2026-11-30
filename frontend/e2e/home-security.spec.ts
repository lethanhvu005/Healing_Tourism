import { expect, test } from '@playwright/test';

test('API HTML remains literal across cards, reviews and dialogs under the production CSP', async ({ page, request }) => {
  const response = await request.get('/api/v1/catalog/tours/?pageSize=6');
  expect(response.ok()).toBeTruthy();
  const body = await response.json();
  const rows = body.data ?? body.results;
  expect(rows.length).toBeGreaterThan(0);
  const attack = '\"><img src=x onerror="window.__xss=1"><svg onload="window.__xss=2">&amp;';
  const title = 'HTML title ' + attack;
  const summary = 'HTML summary ' + attack;
  const comment = 'HTML review ' + attack;
  const tour = { ...rows[0], title, summary, coverImage: { url: 'javascript:alert(1)', altText: title }, destination: { ...rows[0].destination, heroImageUrl: 'data:image/svg+xml,<svg onload=alert(1)>' } };
  await page.route('**/api/v1/catalog/tours/?*', route => route.fulfill({ json: { results: [tour], meta: { page: 1, pageSize: 6, totalItems: 1, totalPages: 1 } } }));
  await page.route('**/api/v1/catalog/home/', route => route.fulfill({ json: { data: {
    tourCount: 1, destinationCount: 1, activityCount: 1, reviewCount: 1, ratingAvg: 4,
    reviews: [{ id: 'security-review', rating: 4, comment, tourTitle: title, tourSlug: tour.slug, destinationName: attack }],
  } } }));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => {
    (window as any).__cspViolations = [];
    document.addEventListener('securitypolicyviolation', event => (window as any).__cspViolations.push(event.violatedDirective));
  });
  const navigation = await page.goto('/');
  const policy = navigation!.headers()['content-security-policy'];
  expect(policy).toContain("script-src 'self';");
  await expect(page.locator('.tilt-card h3').first()).toHaveText(title);
  await expect(page.locator('.tilt-card').first()).toContainText(summary);
  await expect(page.locator('#stories-track')).toContainText(comment);
  await expect(page.locator('#stories-track svg')).toHaveCount(4);
  await page.locator('.tilt-card').first().click();
  await expect(page.locator('#dest-modal-title')).toHaveText(title);
  await expect(page.locator('#dest-modal-desc')).toHaveText(summary);
  await expect(page.locator('#dest-modal-img')).not.toHaveAttribute('src');
  await expect(page.locator('[onerror],[onload],img[src^="javascript:"],img[src^="data:"]')).toHaveCount(0);
  expect(await page.evaluate(() => (window as any).__xss)).toBeUndefined();
  expect(await page.evaluate(() => (window as any).__cspViolations)).toEqual([]);
  expect(errors).toEqual([]);
});
