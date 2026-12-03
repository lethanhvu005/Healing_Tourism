import { dom, safeImageUrl, setImageSource } from './safeDom';
export const money=value=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND'}).format(value);
export function toCard(t){return {
 id:String(t.id),slug:t.slug,title:t.title,location:t.destination.name+', '+t.destination.province,
 primaryCategory:t.activities?.[0]?.name||'Hành trình thiên nhiên',categories:t.activities?.map(a=>a.slug)||[],
 difficulty:t.fitness_level||'Chưa cập nhật',duration:t.durationDays+' ngày',days:t.durationDays,
 elevation:'Chưa cập nhật',season:t.nextOpenDeparture?.startDate||'Chưa có lịch mở bán',
 departure:t.nextOpenDeparture?`${t.nextOpenDeparture.remainingSeats} chỗ trống`:'Chưa có lịch mở bán',
 gps:t.destination.isVerifiedSafe&&t.destination.latitude!=null&&t.destination.longitude!=null?`${t.destination.latitude}, ${t.destination.longitude}`:'Chưa cập nhật tọa độ',
 rating:t.verifiedReviewCount>0?String(t.verifiedRatingAvg):'Chưa có đánh giá',price:Number(t.basePriceVnd),defaultStyle:t.activities?.[0]?.name||'',
 image:safeImageUrl(t.coverImage?.url||t.destination.heroImageUrl),fallbackGrad:'linear-gradient(135deg,#157A74,#0F2419)',
 description:t.summary,highlights:(t.packages?.[0]?.benefits||[])
};}
export function hydrateReference(root,data,cards){
 const brand=data.siteEntries?.find(row=>row.slug==='brand');
 const footer=data.siteEntries?.find(row=>row.slug==='footer');
 const footerBrand=root.querySelector('footer a span.font-display');
 if(brand&&footerBrand){footerBrand.textContent=brand.title;if(brand.imageUrl){const logo=root.querySelector('footer a svg');const img=globalThis.document.createElement('img');setImageSource(img,brand.imageUrl);img.alt='';img.width=36;img.height=28;logo?.replaceWith(img);}}
 const footerCopy=root.querySelector('footer .lg\\:col-span-4 > p');
 if(footer&&footerCopy){
  footerCopy.textContent=footer.summary;
  footer.blocks.forEach(block=>{
   const tag={heading:'h3',quote:'blockquote',bullet:'p',link:'a'}[block.type]||'p';
   const element=globalThis.document.createElement(tag);
   element.textContent=block.text;
   if(block.type==='link'&&typeof block.url==='string'&&(/^(\/[^/\\]|\/$|https:\/\/)/.test(block.url))&&!block.url.includes('\\')&&![...block.url].some(char=>char.charCodeAt(0)<=32))element.setAttribute('href',block.url);
   footerCopy.parentElement.append(element);
  });
 }
 const text=(id,value)=>{const el=root.getElementById(id);if(el)el.textContent=value;};
 const stats=data.overview;
 const counts=[stats?.destinationCount,stats?.tourCount,stats?.reviewCount,stats?.activityCount];
 root.querySelectorAll('.stat-counter').forEach((el,i)=>{if(counts[i]===undefined)el.classList.remove('stat-counter');el.dataset.target=String(counts[i]||0);el.dataset.suffix='';el.dataset.decimals='0';el.textContent=counts[i]===undefined?'—':'0';const label=el.parentElement.nextElementSibling;if(label)label.textContent=['Điểm đến','Hành trình','Đánh giá','Hoạt động'][i];});
 text('home-about-destinations',stats?.destinationCount??'—');
 text('home-destination-count',stats?.destinationCount??'—');text('home-review-rating',stats?.ratingAvg??'Chưa có đánh giá');
 text('home-story-count',stats?stats.reviewCount+' ĐÁNH GIÁ':'ĐÁNH GIÁ KHÁCH HÀNG');
 text('home-review-total',stats?'('+stats.reviewCount+' đánh giá)':'');
 text('home-story-rating',stats?.ratingAvg?stats.ratingAvg+' / 5':'Chưa có đánh giá');
 const track=root.getElementById('filter-track');
 track.querySelectorAll('button').forEach(el=>el.remove());
 track.append(...[{slug:'all',name:'Tất cả'},...data.activities].map((a,i)=>dom`<button type="button" data-filter="${a.slug}" class="filter-tab-btn px-4 py-2.5 text-sm ${i?'text-slateink font-semibold':'text-white font-bold'}">${a.name}</button>`));
 const select=root.getElementById('planner-destination-select');select.replaceChildren(...cards.map(d=>dom`<option value="${d.title}">${d.title}</option>`));
 const styleTemplate=root.querySelector('.style-chip');
 const styleParent=styleTemplate?.parentElement;
 if(styleParent){styleParent.replaceChildren(...data.activities.map((activity,index)=>dom`<button type="button" data-style="${activity.name}" class="style-chip px-3.5 py-2.5 rounded-[8px] text-xs sm:text-sm font-display border transition-all ${index?'font-semibold border-crispborder bg-white text-slateink':'active font-bold border-pine-900 bg-pine-900 text-brandlime'}">${activity.name}</button>`));}

 const first=cards[0];
 ['planner-summary-title','planner-summary-meta','planner-total-price','planner-per-person','planner-eco-badge'].forEach(id=>text(id,''));
 text('planner-summary-title',first?first.title:'Chưa có tour');
 root.querySelectorAll('#planner-form input').forEach(el=>el.remove());
 const pins=[...root.querySelectorAll('.map-hotspot')];
 pins.forEach((pin,i)=>{const d=cards[i];pin.hidden=!d;if(!d){pin.style.display='none';return;}const label=pin.querySelector('span:last-child');if(label)label.textContent=data.tours[i].destination.name;pin.setAttribute('aria-label',d.title);});
 if(!first){root.getElementById('map-canvas').append(dom`<p class="relative z-20 text-white p-8">Chưa có dữ liệu hành trình.</p>`);root.getElementById('hotspot-detail-card').style.visibility='hidden';}
 for(const id of ['map-bg-a','map-bg-b','hotspot-card-img']){const img=root.getElementById(id);img.removeAttribute('src');if(first)setImageSource(img, first.image);}
 text('home-map-count',Math.min(4,cards.length)+' hành trình · Chọn để khám phá');
 // Same four bento compositions and hover reveals, populated exclusively by returned tours.
 root.querySelectorAll('.bento-card').forEach((el,i)=>{
  const d=cards[i];if(!d){el.hidden=true;el.style.display='none';return;}
  el.dataset.action=`openDestinationModal('${d.id}')`;
  const img=el.querySelector('img');if(img){setImageSource(img, d.image);img.alt=d.title;}
  el.querySelector('h3').textContent=d.title;
  const desc=el.querySelector('h3 + p');if(desc)desc.textContent=d.description;
  el.querySelectorAll('span').forEach(tag=>{for(const node of tag.childNodes){if(node.nodeType!==3||!node.textContent.trim())continue;const value=node.textContent.trim();if(/Mountain Trails|Golden Hour Flight|Crystal Clear Lakes|Cozy Campsites/.test(value))node.textContent=d.primaryCategory;else if(/^0[123] \//.test(value))node.textContent=d.duration;else if(value==='Verified Camps')node.textContent='Thời lượng';}});
  const perks=el.querySelector('.bento-perks') || el.querySelector('.flex.flex-wrap.gap-2.mt-5');if(perks)perks.replaceChildren(dom`<span>${d.duration}</span> · <span>${d.difficulty}</span> · <span>${money(d.price)}</span>`);
  el.querySelectorAll('[class*="text-brandlime"]').forEach(label=>{if(!label.querySelector('svg')&&!label.closest('svg')&&!label.classList.contains('bento-perks'))label.textContent=d.duration;});
 });
 if(!cards.length)root.getElementById('experiences').append(dom`<p class="max-w-7xl mx-auto px-6 text-slateink">Chưa có trải nghiệm để hiển thị.</p>`);
 const photos=root.querySelectorAll('#about img,#plan img');photos.forEach((img,i)=>{img.removeAttribute('src');if(cards.length){setImageSource(img, cards[i%cards.length].image);img.alt=cards[i%cards.length].title;}});
 const footerLinks=root.querySelectorAll('footer [data-action^="openDestinationModal"]');footerLinks.forEach((el,i)=>{if(!cards[i]){el.remove();return;}el.textContent=cards[i].title;el.dataset.action=`openDestinationModal('${cards[i].id}')`;});
}
