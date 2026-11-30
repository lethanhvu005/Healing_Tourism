export const escapeHtml=value=>String(value??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;');
export const unescapeHtml=value=>{const el=document.createElement('textarea');el.innerHTML=value;return el.value;};
export const money=value=>new Intl.NumberFormat('vi-VN',{style:'currency',currency:'VND'}).format(value);
const imageUrl=value=>{try{const u=new URL(value,location.origin);return ['http:','https:'].includes(u.protocol)?u.href:'';}catch{return '';}};
export function toCard(t){return {
 id:String(t.id),slug:t.slug,title:escapeHtml(t.title),location:escapeHtml(t.destination.name+', '+t.destination.province),
 primaryCategory:escapeHtml(t.activities?.[0]?.name||'Hành trình thiên nhiên'),categories:t.activities?.map(a=>a.slug)||[],
 difficulty:escapeHtml(t.fitness_level||'Chưa cập nhật'),duration:t.durationDays+' ngày',days:t.durationDays,
 elevation:'Chưa cập nhật',season:t.nextOpenDeparture?.startDate||'Chưa có lịch mở bán',
 departure:t.nextOpenDeparture?`${t.nextOpenDeparture.remainingSeats} chỗ trống`:'Chưa có lịch mở bán',
 gps:t.destination.latitude&&t.destination.longitude?`${t.destination.latitude}, ${t.destination.longitude}`:'Chưa cập nhật tọa độ',
 rating:t.verifiedReviewCount>0?String(t.verifiedRatingAvg):'Chưa có đánh giá',price:Number(t.basePriceVnd),defaultStyle:t.activities?.[0]?.name||'',
 image:escapeHtml(imageUrl(t.coverImage?.url||t.destination.heroImageUrl||'')),fallbackGrad:'linear-gradient(135deg,#157A74,#0F2419)',
 description:escapeHtml(t.summary),highlights:(t.packages?.[0]?.benefits||[]).map(escapeHtml)
};}
export function hydrateReference(root,data,cards,map){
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
 track.insertAdjacentHTML('beforeend',[{slug:'all',name:'Tất cả'},...data.activities].map((a,i)=>`<button type="button" data-filter="${escapeHtml(a.slug)}" class="filter-tab-btn px-4 py-2.5 text-sm ${i?'text-slateink font-semibold':'text-white font-bold'}">${escapeHtml(a.name)}</button>`).join(''));
 const select=root.getElementById('planner-destination-select');select.innerHTML=cards.map(d=>`<option value="${d.title}">${d.title}</option>`).join('');
 const styleTemplate=root.querySelector('.style-chip');
 const styleParent=styleTemplate?.parentElement;
 if(styleParent){styleParent.innerHTML=data.activities.map((activity,index)=>`<button type="button" data-style="${escapeHtml(activity.name)}" class="style-chip px-3.5 py-2.5 rounded-[8px] text-xs sm:text-sm font-display border transition-all ${index?'font-semibold border-crispborder bg-white text-slateink':'active font-bold border-pine-900 bg-pine-900 text-brandlime'}">${escapeHtml(activity.name)}</button>`).join('');}

 const first=cards[0];
 ['planner-summary-title','planner-summary-meta','planner-total-price','planner-per-person','planner-eco-badge'].forEach(id=>text(id,''));
 text('planner-summary-title',first?unescapeHtml(first.title):'Chưa có tour');
 root.querySelectorAll('#planner-form input').forEach(el=>el.remove());
 const pins=[...root.querySelectorAll('.map-hotspot')];
 pins.forEach((pin,i)=>{const d=cards[i];pin.hidden=!d;if(!d){pin.style.display='none';return;}const label=pin.querySelector('span:last-child');if(label)label.textContent=data.tours[i].destination.name;pin.setAttribute('aria-label',unescapeHtml(d.title));});
 if(!first){root.getElementById('map-canvas').insertAdjacentHTML('beforeend','<p class="relative z-20 text-white p-8">Chưa có dữ liệu hành trình.</p>');root.getElementById('hotspot-detail-card').style.visibility='hidden';}
 for(const id of ['map-bg-a','map-bg-b','hotspot-card-img']){const img=root.getElementById(id);img.removeAttribute('src');if(first)img.src=unescapeHtml(first.image);}
 text('home-map-count',Math.min(4,cards.length)+' hành trình · Chọn để khám phá');
 // Same four bento compositions and hover reveals, populated exclusively by returned tours.
 root.querySelectorAll('.bento-card').forEach((el,i)=>{
  const d=cards[i];if(!d){el.hidden=true;el.style.display='none';return;}
  el.dataset.action=`openDestinationModal('${d.id}')`;
  const img=el.querySelector('img');if(img){img.src=unescapeHtml(d.image);img.alt=unescapeHtml(d.title);}
  el.querySelector('h3').textContent=unescapeHtml(d.title);
  const desc=el.querySelector('h3 + p');if(desc)desc.textContent=unescapeHtml(d.description);
  el.querySelectorAll('span').forEach(tag=>{for(const node of tag.childNodes){if(node.nodeType!==3||!node.textContent.trim())continue;const value=node.textContent.trim();if(/Mountain Trails|Golden Hour Flight|Crystal Clear Lakes|Cozy Campsites/.test(value))node.textContent=unescapeHtml(d.primaryCategory);else if(/^0[123] \//.test(value))node.textContent=d.duration;else if(value==='Verified Camps')node.textContent='Thời lượng';}});
  const perks=el.querySelector('.bento-perks') || el.querySelector('.flex.flex-wrap.gap-2.mt-5');if(perks)perks.innerHTML=`<span>${d.duration}</span> · <span>${d.difficulty}</span> · <span>${money(d.price)}</span>`;
  el.querySelectorAll('[class*="text-brandlime"]').forEach(label=>{if(!label.querySelector('svg')&&!label.closest('svg')&&!label.classList.contains('bento-perks'))label.textContent=d.duration;});
 });
 if(!cards.length)root.getElementById('experiences').insertAdjacentHTML('beforeend','<p class="max-w-7xl mx-auto px-6 text-slateink">Chưa có trải nghiệm để hiển thị.</p>');
 const photos=root.querySelectorAll('#about img,#plan img');photos.forEach((img,i)=>{img.removeAttribute('src');if(cards.length){img.src=unescapeHtml(cards[i%cards.length].image);img.alt=unescapeHtml(cards[i%cards.length].title);}});
 const footerLinks=root.querySelectorAll('footer [data-action^="openDestinationModal"]');footerLinks.forEach((el,i)=>{if(!cards[i]){el.remove();return;}el.textContent=unescapeHtml(cards[i].title);el.dataset.action=`openDestinationModal('${cards[i].id}')`;});
}
