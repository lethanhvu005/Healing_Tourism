import { expect, test } from '@playwright/test';

test('hero motion pauses with controls, viewport and reduced-motion preference', async ({ page }) => {
 await page.goto('/');
 await expect(page.locator('.ht-feature-card')).toBeVisible();
 const hero=page.locator('.ht-hero-frame');
 await expect(hero).toHaveClass(/motion-playing/);
 expect(await page.locator('.ht-sunlight').evaluate(el=>getComputedStyle(el).animationName)).toBe('sunlightSway');
 await page.getByRole('button',{name:'Tạm dừng slideshow',exact:true}).click();
 await expect(hero).toHaveClass(/motion-paused/);
 expect(await page.locator('.ht-sunlight').evaluate(el=>getComputedStyle(el).animationPlayState)).toBe('paused');
 await page.getByRole('button',{name:'Tự chuyển slideshow',exact:true}).click();
 await page.locator('#explore').scrollIntoViewIfNeeded();
 await expect(hero).toHaveClass(/motion-paused/);
 await page.evaluate(()=>window.scrollTo({top:0,behavior:'instant'}));
 await expect(hero).toHaveClass(/motion-playing/);
 await page.emulateMedia({reducedMotion:'reduce'});
 await expect(hero).toHaveClass(/motion-paused/);
 await expect(page.locator('.ht-hero-atmosphere')).toBeHidden();
 expect(await page.locator('.ht-feature-card').evaluate(el=>getComputedStyle(el).animationName)).toBe('none');
 await expect(page.getByRole('heading',{level:1})).toBeVisible();
});
