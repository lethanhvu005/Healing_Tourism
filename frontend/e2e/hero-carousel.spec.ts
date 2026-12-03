import { expect, test } from '@playwright/test';

for (const size of [{width:1440,height:900},{width:1366,height:650},{width:768,height:1024},{width:390,height:844},{width:375,height:667}]) {
 test(`hero fits ${size.width}x${size.height}`,async({page})=>{
  await page.setViewportSize(size);await page.goto('/');
  await expect(page.locator('.ht-feature-card')).toBeVisible();
  const result=await page.locator('.ht-hero-frame').evaluate(hero=>{
   const rect=hero.getBoundingClientRect();
   const boxes=['.ht-top-header','.ht-hero-content','.ht-stats-bar','.ht-feature-card','.ht-hero-controls','.ht-scroll-cue'].map(selector=>({selector,rect:hero.querySelector(selector)!.getBoundingClientRect().toJSON()}));
   return {height:rect.height,overflow:document.documentElement.scrollWidth>innerWidth,boxes};
  });
  expect(result.height).toBeLessThanOrEqual(size.height);
  expect(result.overflow).toBe(false);
  for(const box of result.boxes){expect(box.rect.bottom,box.selector).toBeLessThanOrEqual(result.height+1);expect(box.rect.top,box.selector).toBeGreaterThanOrEqual(0);}
  const content=result.boxes.find(b=>b.selector==='.ht-hero-content')!.rect;
  const card=result.boxes.find(b=>b.selector==='.ht-feature-card')!.rect;
  expect(content.right<=card.left || content.bottom<=card.top,'intro and feature card do not overlap').toBe(true);
  await page.screenshot({path:`test-results/hero-${size.width}-${size.height}.png`});
 });
}

test('hero synchronizes next/previous, background, dots, autoplay and pause',async({page})=>{
 await page.goto('/');await expect(page.locator('.ht-feature-card')).toBeVisible();
 const first=await page.locator('.ht-card-title').innerText();
 await page.getByRole('button',{name:'Hành trình tiếp theo',exact:true}).click();
 await expect(page.locator('.ht-card-title')).not.toHaveText(first);
 await expect(page.locator('.ht-slide-count')).toHaveText('02 / 04');
 const cardUrl = new URL((await page.locator('.ht-card-thumb').getAttribute('src'))!, page.url());
 await expect(page.locator('.ht-hero-slide.is-active')).toHaveAttribute('src', cardUrl.href);
 await page.getByRole('button',{name:'Hành trình trước',exact:true}).click();
 await expect(page.locator('.ht-card-title')).toHaveText(first);
 await page.getByRole('button',{name:'Tạm dừng slideshow',exact:true}).click();
 await page.waitForTimeout(6300);
 await expect(page.locator('.ht-card-title')).toHaveText(first);
 await page.getByRole('button',{name:'Tự chuyển slideshow',exact:true}).click();
 // Autoplay intentionally pauses when the hero is mostly outside the viewport.
 await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
 await expect(page.locator('.ht-card-title')).not.toHaveText(first,{timeout:7500});
});
