import { expect, test } from '@playwright/test';

test('homepage uses API rows with reference filters, tilt, map and dialogs', async ({ page, request }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const response = await request.get('/api/v1/catalog/tours/?pageSize=6');
  expect(response.ok()).toBeTruthy();
  const body = await response.json();
  const tours = body.data ?? body.results;
  expect(tours.length).toBeGreaterThan(1);
  await page.setViewportSize({ width: 1440, height: 1000 });
  await page.goto('/');
  await expect(page.locator('.tilt-card')).toHaveCount(tours.length);
  await expect(page.locator('.tilt-card h3').first()).toContainText(tours[0].title);
  await expect(page.locator('.glass-nav')).toHaveCount(0);
  await expect(page.locator('.marquee-ribbon')).toHaveCount(0);
  expect(await page.locator('#destinations').evaluate(el => getComputedStyle(el).paddingTop)).toBe('24px');
  const card = page.locator('.tilt-card').first();
  await card.hover({ position: { x: 40, y: 80 } });
  await page.waitForTimeout(300);
  expect(await card.evaluate(el => el.style.transform)).toContain('perspective');
  await card.click();
  await expect(page.locator('#destination-modal')).toHaveClass(/open/);
  await expect(page.locator('#dest-modal-title')).toHaveText(tours[0].title);
  await page.locator('#dest-modal-plan-btn').click();
  await expect(page.locator('#planner-modal')).toHaveClass(/open/);
  await expect(page.locator('#planner-summary-title')).toHaveText(tours[0].title);
  const price = await page.locator('#planner-total-price').innerText();
  await page.getByRole('button', { name: 'Increase travelers' }).click();
  await expect(page.locator('#planner-total-price')).not.toHaveText(price);
  await page.keyboard.press('Escape');
  await expect(page.locator('#planner-modal')).not.toHaveClass(/open/);
  await page.locator('#explore').scrollIntoViewIfNeeded();
  await page.locator('[data-hotspot="sunrise"]').hover();
  await expect(page.locator('#hotspot-card-title')).toHaveText(tours[1].title);
  expect(await page.locator('#map-route-path').getAttribute('d')).toContain(' C ');
  expect(await page.locator('#map-route-path').evaluate(el => getComputedStyle(el).animationName)).toBe('dashFlow');
  await page.screenshot({ path: 'test-results/home-live-map.png' });
  const filter = page.locator('.filter-tab-btn').nth(1);
  const slug = await filter.getAttribute('data-filter');
  const filteredResponse = page.waitForResponse(r => r.url().includes('activity='+slug));
  await filter.click();
  const filteredBody = await (await filteredResponse).json();
  await expect(page.locator('.tilt-card')).toHaveCount((filteredBody.data ?? filteredBody.results).length);
  expect(await page.locator('#filter-slider-pill').evaluate(el => el.style.transform)).toContain('translate3d');
  await page.locator('#about').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  expect(await page.locator('#about .parallax-el').first().evaluate(el => el.style.transform)).toContain('translate3d');
  expect(errors).toEqual([]);
});

for (const width of [390, 768]) {
  test('homepage fits '+width+'px and dialogs remain usable', async ({ page }) => {
    await page.setViewportSize({width, height: 844});
    await page.goto('/');
    await expect(page.locator('.tilt-card').first()).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
    await page.locator('.tilt-card').first().click();
    await expect(page.locator('#destination-modal')).toHaveClass(/open/);
    await page.getByRole('button', {name:'Close destination modal'}).click();
    await page.locator('#explore').scrollIntoViewIfNeeded();
    await page.locator('[data-hotspot="lakes"]').click();
    await page.waitForTimeout(350);
    await page.screenshot({path:'test-results/home-live-'+width+'.png'});
  });
}

test('review carousel renders supplied API reviews and handles keyboard navigation', async ({ page }) => {
  // Browser-only fixture verifies carousel mechanics without inserting fake reviews into the database.
  await page.route('**/api/v1/catalog/home/', route => route.fulfill({json:{data:{tourCount:9,destinationCount:9,activityCount:5,reviewCount:4,ratingAvg:4,reviews:Array.from({length:4},(_,i)=>({id:String(i),rating:4,comment:'API review '+i,tourTitle:'API tour',tourSlug:'api-tour',destinationName:'API destination'}))}}}));
  await page.setViewportSize({width:1440,height:1000});
  await Promise.all([
    page.waitForResponse(r => r.url().includes('/catalog/activities/')),
    page.waitForResponse(r => r.url().includes('/catalog/tours/')),
    page.goto('/'),
  ]);
  await expect(page.locator('#stories-track')).toContainText('API review 0');
  await expect(page.locator('.tilt-card').first()).toBeAttached();
  await page.locator('#next-story-btn').scrollIntoViewIfNeeded();
  await page.locator('#next-story-btn').click();
  await expect(page.locator('#stories-track')).toContainText('API review 3');
  await expect(page.locator('#stories-track')).not.toContainText('API review 0');
  await page.locator('#newsletter-input').fill('preview@example.test');
  await page.locator('#newsletter-form button').click();
  await expect(page).toHaveURL(/\/newsletter$/);
  await expect(page.getByRole('checkbox')).not.toBeChecked();
  await expect(page.getByRole('heading', { name: 'Bản tin Healing Tourism' })).toBeVisible();
});

test('reduced motion disables decorative movement and route remount has no stale handlers', async ({ page }) => {
  const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));
  await page.emulateMedia({reducedMotion:'reduce'});
  await page.goto('/');
  await expect(page.locator('.tilt-card').first()).toBeVisible();
  expect(await page.locator('#map-route-path').evaluate(el=>getComputedStyle(el).animationName)).toBe('none');
  await page.locator('.ht-btn-explore').first().click();
  await expect(page).toHaveURL(/\/tours$/);
  await page.locator('.brand').click();
  await expect(page.locator('.tilt-card').first()).toBeVisible();
  await page.locator('.tilt-card').first().click();
  await expect(page.locator('#destination-modal')).toHaveClass(/open/);
  await page.keyboard.press('Escape');
  expect(await page.evaluate(()=>document.body.style.overflow)).not.toBe('hidden');
  expect(errors).toEqual([]);
});
