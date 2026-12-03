import { dom, setImageSource } from './safeDom';
import { toCard, money, hydrateReference } from './referenceData';
import { fetchToursPage } from '../../../services/api/catalogApi';
// Ported from index_bottom.html; DOM queries are scoped to this component. No eval or global handlers.
export function mountReference(root, navigate, data) {
 const cleanups=[]; const frames=new Set(); const timers=new Set(); const intervals=new Set(); let disposed=false; let mapResizeObserver;
 const motion=globalThis.matchMedia('(prefers-reduced-motion: reduce)').matches;
 const previousOverflow=globalThis.document.body.style.overflow;
 const listen=(target,type,fn,options)=>{target.addEventListener(type,fn,options);cleanups.push(()=>target.removeEventListener(type,fn,options));};
 const window=new Proxy(globalThis.window,{get(target,key){if(key==='addEventListener')return(type,fn,opts)=>listen(target,type,fn,opts);const value=Reflect.get(target,key,target);return typeof value==='function'?value.bind(target):value;}});
 const document=new Proxy(globalThis.document,{get(target,key){if(key==='getElementById')return id=>root.getElementById(id);if(key==='querySelector'||key==='querySelectorAll')return root[key].bind(root);if(key==='addEventListener')return(type,fn,opts)=>listen(root,type,fn,opts);const value=Reflect.get(target,key,target);return typeof value==='function'?value.bind(target):value;}});
 const requestAnimationFrame=fn=>{if(disposed)return 0;const id=globalThis.requestAnimationFrame(t=>{frames.delete(id);if(!disposed)fn(t);});frames.add(id);return id;};
 const setTimeout=(fn,ms)=>{const id=globalThis.setTimeout(()=>{timers.delete(id);if(!disposed)fn();},ms);timers.add(id);return id;};
 const setInterval=(fn,ms)=>{const id=globalThis.setInterval(()=>{if(!disposed&&!motion&&!globalThis.document.hidden)fn();},ms);intervals.add(id);return id;};

    /* -----------------------------------------------------------------------
       CATEGORY COLOR HELPER (Emerald Mountains, Teal Lakes, Warm Amber Camps)
    ----------------------------------------------------------------------- */
    function getCategoryPillStyle(category) {
      if (category === 'Crystal Clear Lakes') {
        return {
          bg: 'bg-laketeal-soft/95',
          text: 'text-laketeal',
          dot: 'bg-laketeal'
        };
      }
      if (category === 'Cozy Campsites') {
        return {
          bg: 'bg-sunrise-soft/95',
          text: 'text-sunrise-dark',
          dot: 'bg-sunrise'
        };
      }
      return {
        bg: 'bg-botanical-soft/95',
        text: 'text-botanical',
        dot: 'bg-botanical'
      };
    }

    /* -----------------------------------------------------------------------
       DATA: 6 CURATED DESTINATIONS
    ----------------------------------------------------------------------- */
    let destinations = data.tours.map(toCard);
 const allDestinations = new Map(destinations.map(d=>[d.id,d]));

    /* -----------------------------------------------------------------------
       DATA: 4 DEEP-PINE TRAIL MAP HOTSPOTS (with Telemetry & Season)
    ----------------------------------------------------------------------- */
    const hotspotOrder = ['mountains', 'sunrise', 'lakes', 'campsites'];

    const hotspotData = Object.fromEntries(hotspotOrder.map((key,index)=>{
 const d=destinations[index];if(!d)return [key,null];
 return [key,{title:d.title,badge:d.location,difficulty:d.difficulty,diffColor:'bg-brandlime',elevation:d.elevation,duration:d.duration,season:d.season,gps:d.gps,temp:'Điều kiện thời tiết: chưa cập nhật',status:d.departure,desc:d.description,cardImg:d.image,bgImg:d.image,destIndex:d.id}];
}));

    /* -----------------------------------------------------------------------
       DATA: 6 TRAVELER STORIES
    ----------------------------------------------------------------------- */
    const travelerStories = (data.overview?.reviews ?? []).map((r,i)=>({name:'Khách đã đánh giá',city:r.destinationName,initials:'HT',avatarBg:'bg-botanical-soft text-botanical',trail:r.tourTitle,slug:r.tourSlug,destId:i,quote:r.comment,rating:r.rating}));

    /* -----------------------------------------------------------------------
       1. SCROLL PROGRESS BAR & SMOOTH PARALLAX
    ----------------------------------------------------------------------- */
    hydrateReference(root,data,destinations,hotspotData);
 const progressBar = document.getElementById('scroll-progress-bar');
    const parallaxNodes = document.querySelectorAll('.parallax-el');

    function handleScroll() {
      const scrollTop = window.scrollY;
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const pct = docHeight > 0 ? (scrollTop / docHeight) * 100 : 0;
      progressBar.style.width = `${Math.min(100, Math.max(0, pct))}%`;

      if (!motion && window.innerWidth >= 768) {
        parallaxNodes.forEach(el => {
          const rect = el.getBoundingClientRect();
          if (rect.top < window.innerHeight && rect.bottom > 0) {
            const speed = parseFloat(el.dataset.speed || '0.05');
            const centerOffset = (rect.top + rect.height / 2) - (window.innerHeight / 2);
            el.style.transform = `translate3d(0, ${centerOffset * speed}px, 0)`;
          }
        });
      }
    }

    let scrollRaf = false;
    window.addEventListener('scroll', () => {
      if (!scrollRaf) {
        requestAnimationFrame(() => {
          handleScroll();
          scrollRaf = false;
        });
        scrollRaf = true;
      }
    }, { passive: true });
    handleScroll();

    /* -----------------------------------------------------------------------
       2. MOBILE NAVIGATION DRAWER
    ----------------------------------------------------------------------- */
    const mobileMenu = document.getElementById('mobile-menu');
    const mobileMenuBtn = document.getElementById('mobile-menu-btn');

    function toggleMobileMenu(force = null) {
      if(!mobileMenu)return;
      const hidden = mobileMenu.classList.contains('hidden');
      const show = force !== null ? force : hidden;
      mobileMenu.classList.toggle('hidden', !show);
    }

    if (mobileMenuBtn) {
      mobileMenuBtn.addEventListener('click', () => toggleMobileMenu());
    }

    /* -----------------------------------------------------------------------
       3. STAGGERED SCROLL REVEALS & ANIMATED STAT COUNTERS
    ----------------------------------------------------------------------- */
    const revealObserver = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          revealObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -36px 0px' });

    document.querySelectorAll('.reveal-item').forEach(el => revealObserver.observe(el));

    function animateCounter(el) {
      const target = parseFloat(el.dataset.target);
      const decimals = parseInt(el.dataset.decimals || '0', 10);
      const suffix = el.dataset.suffix || '';
      const duration = 1450;
      const startTime = performance.now();

      function tick(now) {
        const t = Math.min(1, (now - startTime) / duration);
        const eased = t === 1 ? 1 : 1 - Math.pow(2, -10 * t);
        const val = target * eased;
        el.textContent = `${decimals > 0 ? val.toFixed(decimals) : Math.round(val)}${suffix}`;
        if (t < 1) requestAnimationFrame(tick);
      }
      requestAnimationFrame(tick);
    }

    const counterObserver = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          animateCounter(entry.target);
          counterObserver.unobserve(entry.target);
        }
      });
    }, { threshold: 0.4 });

    document.querySelectorAll('.stat-counter').forEach(el => counterObserver.observe(el));

    /* -----------------------------------------------------------------------
       4. MAGNETIC PILL BUTTON MICRO-INTERACTION
    ----------------------------------------------------------------------- */
    function bindMagneticButtons() {
      if (motion || window.matchMedia('(hover: none)').matches) return;
      document.querySelectorAll('.magnetic-target').forEach(btn => {
        if (btn.dataset.magneticBound) return;
        btn.dataset.magneticBound = 'true';

        btn.addEventListener('mousemove', (e) => {
          const rect = btn.getBoundingClientRect();
          const dx = (e.clientX - (rect.left + rect.width / 2)) * 0.17;
          const dy = (e.clientY - (rect.top + rect.height / 2)) * 0.21;
          btn.style.transform = `translate3d(${dx}px, ${dy}px, 0)`;
        });
        btn.addEventListener('mouseleave', () => {
          btn.style.transform = 'translate3d(0, 0, 0)';
        });
      });
    }
    bindMagneticButtons();

    /* -----------------------------------------------------------------------
       5. DESTINATIONS GRID + DARK-PINE SLIDING FILTER + 3D TILT & SUNLIT GLARE
    ----------------------------------------------------------------------- */
    const destGrid = document.getElementById('destinations-grid');
    const visibleCountEl = document.getElementById('visible-dest-count');
    const filterTrack = document.getElementById('filter-track');
    const filterSliderPill = document.getElementById('filter-slider-pill');
    let filterRequest;cleanups.push(()=>filterRequest?.abort());
    const filterButtons = document.querySelectorAll('.filter-tab-btn');
    let currentFilterBtn = filterButtons[0];

    function moveFilterPill(btn) {
      if (!btn || !filterSliderPill || !filterTrack) return;
      const trackRect = filterTrack.getBoundingClientRect();
      const btnRect = btn.getBoundingClientRect();
      const x = btnRect.left - trackRect.left - 4;
      const y = btnRect.top - trackRect.top - 4;
      filterSliderPill.style.width = `${btnRect.width}px`;
      filterSliderPill.style.height = `${btnRect.height}px`;
      filterSliderPill.style.transform = `translate3d(${x}px, ${y}px, 0)`;
    }

    function attachCardTilt() {
      if (window.matchMedia('(hover: none)').matches) return;
      document.querySelectorAll('.tilt-card').forEach(card => {
        card.addEventListener('mousemove', (e) => {
          const rect = card.getBoundingClientRect();
          const x = e.clientX - rect.left;
          const y = e.clientY - rect.top;
          const rY = ((x / rect.width) - 0.5) * 8.5;
          const rX = ((y / rect.height) - 0.5) * -8.5;
          card.style.transform = `perspective(900px) rotateX(${rX}deg) rotateY(${rY}deg) translateY(-6px)`;
          card.style.setProperty('--mx', `${(x / rect.width) * 100}%`);
          card.style.setProperty('--my', `${(y / rect.height) * 100}%`);
        });
        card.addEventListener('mouseleave', () => {
          card.style.transform = 'perspective(900px) rotateX(0deg) rotateY(0deg) translateY(0px)';
        });
      });
    }

    function renderDestinations() {
      const items = destinations;

      if (!items.length && data.catalogStatus === 'loading') {
        visibleCountEl.textContent = '…';
        destGrid.setAttribute('aria-busy', 'true');
        destGrid.replaceChildren(...Array.from({length: 6}, () => dom`<div class="catalog-skeleton" aria-hidden="true"><div></div><span></span><span></span></div>`));
        return;
      }
      destGrid.removeAttribute('aria-busy');
      if (!items.length && data.catalogStatus === 'error') {
        visibleCountEl.textContent = '—';
        destGrid.replaceChildren();
        return;
      }
      visibleCountEl.textContent = items.length;

      if(!items.length){destGrid.replaceChildren(dom`<p class="text-slateink py-8 col-span-full" role="status">Chưa có hành trình phù hợp.</p>`);return;}
      destGrid.replaceChildren(...items.map((d, idx) => {
        const catStyle = getCategoryPillStyle(d.primaryCategory);
        return dom`
          <article
            data-action="openDestinationModal('${d.id}')"
            tabindex="0"
            class="tilt-card card-enter p-3.5 flex flex-col justify-between cursor-pointer group"
            style="animation-delay: ${idx * 55}ms;"
          >
            <div class="tilt-glare" aria-hidden="true"></div>

            <div>
              <!-- Vibrant Nature Photo Frame (8px radius) -->
              <div class="relative h-56 sm:h-60 rounded-[8px] overflow-hidden" style="background: ${d.fallbackGrad};">
                <img
                  src="${d.image}"
                  alt="${d.title} in ${d.location}"
                  loading="lazy"
                  class="photo-zoom w-full h-full object-cover"
                />
                <div class="absolute inset-0 bg-gradient-to-t from-pine-950/42 via-transparent to-transparent"></div>

                <!-- Top Row: 6px Rating Chip + 8px Square-Rounded Expand Button -->
                <div class="absolute top-3 left-3 right-3 flex items-center justify-between gap-2">
                  <span class="glass-pill-light rounded-[6px] px-2.5 py-1 text-xs font-display font-extrabold text-pine-900 inline-flex items-center gap-1">
                    <span class="text-sunrise">★</span> ${d.rating}
                  </span>

                  <button
                    type="button"
                    aria-label="Inspect ${d.title}"
                    class="w-8 h-8 rounded-[8px] glass-pill-light text-pine-900 flex items-center justify-center group-hover:bg-brandlime transition-all duration-300 shrink-0"
                  >
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" stroke-width="2.3" viewBox="0 0 24 24">
                      <path stroke-linecap="round" stroke-linejoin="round" d="M7 17 17 7M8 7h9v9"/>
                    </svg>
                  </button>
                </div>

                <!-- Bottom Category-Coded Translucent Tag (6px radius) -->
                <div class="absolute bottom-3 left-3">
                  <span class="${catStyle.bg} ${catStyle.text} backdrop-blur-md rounded-[6px] px-2.5 py-1 text-[11px] font-display font-bold inline-flex items-center gap-1.5 shadow-sm">
                    <span class="w-1.5 h-1.5 rounded-full ${catStyle.dot}"></span>
                    ${d.primaryCategory}
                  </span>
                </div>
              </div>

              <!-- Card Details -->
              <div class="px-1.5 pt-4">
                <div class="flex items-start justify-between gap-2">
                  <h3 class="text-xl font-extrabold text-pine-900 tracking-tight group-hover:text-botanical transition-colors">
                    ${d.title}
                  </h3>
                  <span class="text-[11px] font-display font-bold text-mutedink bg-meadow px-2.5 py-1 rounded-[6px] shrink-0 mt-0.5">
                    ${d.difficulty}
                  </span>
                </div>

                <p class="mt-1.5 text-xs sm:text-sm font-medium text-slateink flex items-center gap-1.5">
                  <svg class="w-4 h-4 text-botanical shrink-0" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M12 21s-6-5.686-6-10a6 6 0 1 1 12 0c0 4.314-6 10-6 10z"/>
                    <circle cx="12" cy="11" r="2.2"/>
                  </svg>
                  <span>${d.location}</span>
                </p>

                <p class="mt-2.5 text-sm text-slateink leading-relaxed line-clamp-2">
                  ${d.description}
                </p>
              </div>
            </div>

            <!-- Footer Row -->
            <div class="mt-5 mx-1.5 pt-3.5 border-t border-crispborder flex items-center justify-between gap-2">
              <div class="flex items-center gap-2 text-xs font-semibold text-mutedink">
                <span class="px-2.5 py-1 rounded-[6px] bg-meadow text-pine-900 font-bold">${d.duration}</span>
                <span>•</span>
                <span>${d.elevation}</span>
              </div>
              <div class="text-right">
                <span class="text-lg font-extrabold text-pine-900 font-display">${money(d.price)}</span>
                <span class="text-[11px] font-medium text-mutedink"> / guest</span>
              </div>
            </div>
          </article>
        `;
      }));

      attachCardTilt();
    }

    filterButtons.forEach(btn => {
      btn.addEventListener('click', async () => {
        currentFilterBtn = btn;
        filterButtons.forEach(b => {
          const isActive = b === btn;
          b.classList.toggle('text-white', isActive);
          b.classList.toggle('font-bold', isActive);
          b.classList.toggle('text-slateink', !isActive);
          b.classList.toggle('font-semibold', !isActive);
          const dot = b.querySelector('.filter-dot');
          if (dot) {
            dot.classList.toggle('opacity-100', isActive);
            dot.classList.toggle('opacity-0', !isActive);
          }
        });
        moveFilterPill(btn);
        filterRequest?.abort();filterRequest=new AbortController();const request=filterRequest;
        destGrid.setAttribute('aria-busy','true');
        try{const response=await fetchToursPage({pageSize:6,activity:btn.dataset.filter==='all'?undefined:btn.dataset.filter},request.signal);if(disposed||request.signal.aborted)return;destinations=response.items.map(toCard);destinations.forEach(d=>allDestinations.set(d.id,d));renderDestinations();}
        catch(error){if(!request.signal.aborted&&!disposed)destGrid.replaceChildren(dom`<p role="alert" class="text-slateink py-8">Không tải được tour. Chọn lại bộ lọc để thử lại.</p>`);}
        finally{if(!disposed&&request===filterRequest)destGrid.removeAttribute('aria-busy');}
      });
    });

    renderDestinations('all');
    window.addEventListener('load', () => moveFilterPill(currentFilterBtn));
    window.addEventListener('resize', () => moveFilterPill(currentFilterBtn));
    setTimeout(() => moveFilterPill(currentFilterBtn), 120);

    /* -----------------------------------------------------------------------
       6. DEEP ALPINE INTERACTIVE TRAIL MAP HOTSPOTS + PIXEL-PERFECT SVG PATH
    ----------------------------------------------------------------------- */
    const mapCanvas = document.getElementById('map-canvas');
    const mapRouteSvg = document.getElementById('map-route-svg');
    const mapRoutePath = document.getElementById('map-route-path');
    const mapRouteGlow = document.getElementById('map-route-glow');
    const hotspotPins = document.querySelectorAll('#map-canvas .map-hotspot');
    const hotspotCard = document.getElementById('hotspot-detail-card');
    const mapBgA = document.getElementById('map-bg-a');
    const mapBgB = document.getElementById('map-bg-b');
    let activeBgSlot = 'a';
    let activeHotspotKey = '';

    /**
     * Generates a smooth Catmull-Rom-to-Cubic-Bézier SVG path passing
     * dead-center through each hotspot dot's exact pixel coordinate.
     */
    function buildSmoothTrailPath(pts) {
      if (pts.length < 2) return '';
      let d = `M ${pts[0].x.toFixed(1)} ${pts[0].y.toFixed(1)}`;
      for (let i = 0; i < pts.length - 1; i++) {
        const p0 = pts[i - 1] || pts[i];
        const p1 = pts[i];
        const p2 = pts[i + 1];
        const p3 = pts[i + 2] || p2;
        const tension = 0.24;
        const cp1x = p1.x + (p2.x - p0.x) * tension;
        const cp1y = p1.y + (p2.y - p0.y) * tension;
        const cp2x = p2.x - (p3.x - p1.x) * tension;
        const cp2y = p2.y - (p3.y - p1.y) * tension;
        d += ` C ${cp1x.toFixed(1)} ${cp1y.toFixed(1)}, ${cp2x.toFixed(1)} ${cp2y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
      }
      return d;
    }

    /**
     * Reads exact bounding rects of the 4 .hotspot-dot elements relative to #map-canvas
     * and synchronizes the SVG viewBox & path automatically on resize / load.
     */
    function updateMapTrailPath() {
      if (!mapCanvas || !mapRouteSvg || !mapRoutePath) return;
      const canvasRect = mapCanvas.getBoundingClientRect();
      if (canvasRect.width === 0 || canvasRect.height === 0) return;

      const points = hotspotOrder.map(key => {
        const dot = mapCanvas.querySelector(`.map-hotspot[data-hotspot="${key}"] .hotspot-dot`);
        if (!dot) return null;
        const r = dot.getBoundingClientRect();
        return {
          x: r.left - canvasRect.left + r.width / 2,
          y: r.top - canvasRect.top + r.height / 2
        };
      }).filter(Boolean);

      if (points.length < 2) return;
      mapRouteSvg.setAttribute('viewBox', `0 0 ${canvasRect.width} ${canvasRect.height}`);
      const pathD = buildSmoothTrailPath(points);
      mapRoutePath.setAttribute('d', pathD);
      if (mapRouteGlow) mapRouteGlow.setAttribute('d', pathD);
    }

    // Auto-update SVG trail path on load, fonts ready, ResizeObserver & window resize
    if (window.ResizeObserver && mapCanvas) {
      mapResizeObserver = new ResizeObserver(() => requestAnimationFrame(updateMapTrailPath));
      mapResizeObserver.observe(mapCanvas);
    }
    window.addEventListener('load', updateMapTrailPath);
    window.addEventListener('resize', updateMapTrailPath);
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(() => requestAnimationFrame(updateMapTrailPath));
    }
    requestAnimationFrame(updateMapTrailPath);

    function crossfadeMapBg(nextUrl) {
      const incoming = activeBgSlot === 'a' ? mapBgB : mapBgA;
      const outgoing = activeBgSlot === 'a' ? mapBgA : mapBgB;
      if (!incoming || !outgoing) return;

      let swapped = false;
      const finishSwap = () => {
        if (swapped || disposed) return;
        swapped = true;
        incoming.classList.remove('opacity-0');
        incoming.classList.add('opacity-60');
        outgoing.classList.remove('opacity-60');
        outgoing.classList.add('opacity-0');
        activeBgSlot = activeBgSlot === 'a' ? 'b' : 'a';
      };

      incoming.onload = finishSwap;
      setImageSource(incoming, nextUrl);
      if (incoming.complete && incoming.naturalWidth) finishSwap();
    }

    function bindHotspotActions(destIdx) {
      document.getElementById('hotspot-card-btn').onclick = () => openDestinationModal(destIdx);
      document.getElementById('hotspot-expand-icon').onclick = () => openDestinationModal(destIdx);
    }

    function selectHotspot(key) {
      if (!hotspotData[key] || key === activeHotspotKey) return;
      activeHotspotKey = key;
      const data = hotspotData[key];

      hotspotPins.forEach(pin => {
        pin.classList.toggle('active', pin.dataset.hotspot === key);
      });

      // Update live GPS telemetry immediately
      document.getElementById('telemetry-gps').textContent = data.gps;
      document.getElementById('telemetry-temp').textContent = data.temp;
      document.getElementById('telemetry-status').textContent = data.status;

      // Crossfade left map photo
      crossfadeMapBg(data.bgImg);

      // Smoothly swap right detail panel content
      hotspotCard.classList.add('switching');
      setTimeout(() => {
        if(key !== activeHotspotKey)return;
        setImageSource(document.getElementById('hotspot-card-img'), data.cardImg);
        document.getElementById('hotspot-card-badge').textContent = data.badge;
        document.getElementById('hotspot-card-title').textContent = data.title;
        document.getElementById('hotspot-card-elevation').textContent = data.elevation;
        document.getElementById('hotspot-card-desc').textContent = data.desc;
        document.getElementById('hotspot-card-difficulty').textContent = data.difficulty;
        document.getElementById('hotspot-difficulty-dot').className = `w-2 h-2 rounded-full ${data.diffColor} shrink-0`;
        document.getElementById('hotspot-card-duration').textContent = data.duration;
        document.getElementById('hotspot-card-season').textContent = data.season;
        bindHotspotActions(data.destIndex);
        hotspotCard.classList.remove('switching');
      }, 190);
    }

    function stepHotspot(delta) {
      const available = hotspotOrder.filter(key=>hotspotData[key]);
      if(!available.length)return;
      selectHotspot(available[(available.indexOf(activeHotspotKey)+delta+available.length)%available.length]);
    }

    document.getElementById('hotspot-prev-btn').addEventListener('click', () => stepHotspot(-1));
    document.getElementById('hotspot-next-btn').addEventListener('click', () => stepHotspot(1));

    if(hotspotData.mountains) selectHotspot('mountains');
    hotspotPins.forEach(pin => {
      pin.addEventListener('click', () => selectHotspot(pin.dataset.hotspot));
      pin.addEventListener('mouseenter', () => {
        if (!motion && window.innerWidth >= 1024) selectHotspot(pin.dataset.hotspot);
      });
    });

    /* -----------------------------------------------------------------------
       7. TRAVELER STORIES AUTO-ADVANCING CAROUSEL (12px cards, 6px tags)
    ----------------------------------------------------------------------- */
    const storiesTrack = document.getElementById('stories-track');
    const storiesDots = document.getElementById('stories-dots');
    const storyProgress = document.getElementById('testimonial-progress');
    let storyPage = 0;
    let progressVal = 0;
    let sliderPaused = false;

    function getStoriesPerPage() {
      if (window.innerWidth >= 1024) return 3;
      if (window.innerWidth >= 768) return 2;
      return 1;
    }

    function getTotalStoryPages() {
      return Math.max(1, Math.ceil(travelerStories.length / getStoriesPerPage()));
    }

    function renderStories() {
      const perPage = getStoriesPerPage();
      const totalPages = getTotalStoryPages();
      if (storyPage >= totalPages) storyPage = 0;

      const slice = travelerStories.slice(storyPage * perPage, storyPage * perPage + perPage);

      if(!slice.length){storiesTrack.replaceChildren(dom`<p class="text-slateink col-span-full py-8">${data.overviewError?'Không tải được đánh giá. Vui lòng tải lại trang.':data.overview?'Chưa có đánh giá từ khách hàng.':'Đang tải đánh giá…'}</p>`);storiesDots.replaceChildren();return;}
      storiesTrack.replaceChildren(...slice.map((story, idx) => dom`
        <article class="card-enter bg-white border border-crispborder rounded-[12px] p-6 sm:p-7 shadow-card-soft hover:shadow-card-hover transition-all flex flex-col justify-between" style="animation-delay: ${idx * 70}ms;">
          <div>
            <!-- 5 Warm Sunrise Golden Stars (#E59524) + 6px Verified Badge -->
            <div class="flex items-center justify-between mb-5">
              <div class="flex items-center gap-1 text-sunrise" aria-label="${story.rating} trên 5 sao">
                ${Array.from({length:Math.max(0,Math.min(5,Math.floor(Number(story.rating)||0)))},()=>dom`<svg class="w-4 h-4 fill-current" viewBox="0 0 20 20"><path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z"/></svg>`)}
              </div>
              <span class="px-2.5 py-0.5 rounded-[6px] bg-botanical-soft text-[11px] font-display font-bold text-botanical">Đánh giá khách hàng</span>
            </div>

            <p class="text-pine-900 text-sm sm:text-base leading-relaxed">
              "${story.quote}"
            </p>
          </div>

          <div class="mt-6 pt-5 border-t border-crispborder">
            <div class="flex items-center gap-3.5">
              <div class="w-10 h-10 rounded-[8px] ${story.avatarBg} border border-crispborder flex items-center justify-center font-display font-extrabold text-sm shrink-0">
                ${story.initials}
              </div>
              <div>
                <div class="font-display font-extrabold text-pine-900 text-sm">${story.name}</div>
                <div class="text-xs text-mutedink">${story.city}</div>
              </div>
            </div>

            <button type="button" data-tour-slug="${story.slug}" class="mt-4 inline-flex items-center gap-2 px-3 py-1.5 rounded-[6px] bg-meadow hover:bg-botanical-soft text-xs font-display font-bold text-pine-900 hover:text-botanical transition-colors cursor-pointer">
              <span class="w-1.5 h-1.5 rounded-full bg-botanical"></span>
              Completed: ${story.trail}
            </button>
          </div>
        </article>
      `));

      storiesDots.replaceChildren(...Array.from({ length: totalPages }, (_, i) => dom`
        <button
          type="button"
          data-action="goToStoryPage(${i})"
          aria-label="Go to slide ${i + 1}"
          class="h-1.5 rounded-[4px] transition-all duration-300 cursor-pointer ${i === storyPage ? 'w-8 bg-pine-900' : 'w-2.5 bg-pine-900/20 hover:bg-botanical'}"
        ></button>
      `));
    }

    function goToStoryPage(idx) {
      const total = getTotalStoryPages();
      storyPage = ((idx % total) + total) % total;
      progressVal = 0;
      renderStories();
    }

    document.getElementById('prev-story-btn').addEventListener('click', () => goToStoryPage(storyPage - 1));
    document.getElementById('next-story-btn').addEventListener('click', () => goToStoryPage(storyPage + 1));

    const storiesViewport = document.getElementById('stories-viewport');
    storiesViewport.addEventListener('mouseenter', () => { sliderPaused = true; });
    storiesViewport.addEventListener('mouseleave', () => { sliderPaused = false; });
    storiesViewport.addEventListener('focusin', () => { sliderPaused = true; });
    storiesViewport.addEventListener('focusout', () => { sliderPaused = false; });

    setInterval(() => {
      if (sliderPaused || travelerStories.length === 0) return;
      progressVal += 1.6;
      if (progressVal >= 100) {
        goToStoryPage(storyPage + 1);
      }
      storyProgress.style.width = `${progressVal}%`;
    }, 100);

    window.addEventListener('resize', renderStories);
    renderStories();

    /* -----------------------------------------------------------------------
       8. MODALS (DESTINATION DETAIL & INTERACTIVE TRIP PLANNER)
    ----------------------------------------------------------------------- */
    let returnFocus;
    function openModal(id) {
      const el = document.getElementById(id);
      if (!el) return;
      returnFocus = root.activeElement || globalThis.document.activeElement;
      el.classList.add('open');
      document.body.style.overflow = 'hidden';
      bindMagneticButtons();
      el.setAttribute('role', 'dialog');
      el.setAttribute('aria-modal', 'true');
      el.querySelector('button,input,select')?.focus();
    }

    function closeModal(id) {
      const el = document.getElementById(id);
      if (!el) return;
      el.classList.remove('open');
      if (!document.querySelector('.modal-backdrop.open')) {
        document.body.style.overflow = '';
      }
      returnFocus?.focus();
    }

    document.querySelectorAll('.modal-backdrop').forEach(modal => {
      modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal(modal.id);
      });
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-backdrop.open').forEach(m => closeModal(m.id));
      }
    });

    function openDestinationModal(destId) {
      const d = allDestinations.get(String(destId));
      if (!d) return;

      const catStyle = getCategoryPillStyle(d.primaryCategory);
      const img = document.getElementById('dest-modal-img');
      img.style.opacity = '1';
      setImageSource(img, d.image);
      img.alt = d.title;

      const catBadge = document.getElementById('dest-modal-category');
      catBadge.className = `rounded-[6px] px-3 py-1 text-xs font-display font-bold shadow-sm ${catStyle.bg} ${catStyle.text}`;
      catBadge.textContent = d.primaryCategory;

      document.getElementById('dest-modal-rating').replaceChildren(dom`<span class="text-sunrise">★</span> ${d.rating}`);
      document.getElementById('dest-modal-title').textContent = d.title;
      document.getElementById('dest-modal-location').replaceChildren(dom`
        <svg class="w-4 h-4 text-botanical shrink-0" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" d="M12 21s-6-5.686-6-10a6 6 0 1 1 12 0c0 4.314-6 10-6 10z"/>
          <circle cx="12" cy="11" r="2.2"/>
        </svg>
        <span>${d.location}</span>
      `);
      document.getElementById('dest-modal-price').textContent = money(d.price);
      document.getElementById('dest-modal-desc').textContent = d.description;
      document.getElementById('dest-modal-duration').textContent = d.duration;
      document.getElementById('dest-modal-difficulty').textContent = d.difficulty;
      document.getElementById('dest-modal-elevation').textContent = d.elevation;
      document.getElementById('dest-modal-season').textContent = d.season;
      document.getElementById('dest-modal-highlights').replaceChildren(...d.highlights
        .map(h => dom`<li class="flex items-start gap-2.5"><span class="w-5 h-5 rounded-[6px] bg-botanical text-white flex items-center justify-center text-[11px] font-bold shrink-0 mt-0.5">✓</span><span>${h}</span></li>`));

      document.getElementById('dest-modal-plan-btn').onclick = () => {
        closeModal('destination-modal');
        openPlannerModal(d.defaultStyle, d.title);
      };

      openModal('destination-modal');
    }

    // Trip Planner Real-Time Pricing & Eco Impact
    const styleMultipliers = Object.fromEntries(data.activities.map(a=>[a.name,1]));

    const destRates = Object.fromEntries(destinations.map(d=>[d.title,d.price]));

    const planner = { destination:destinations[0]?.title || '',style:data.activities[0]?.name || '',days:destinations[0]?.days || 1,travelers:2 };

    const destSelect = document.getElementById('planner-destination-select');
    const daysSlider = document.getElementById('planner-days-slider');
    const styleChips = document.querySelectorAll('.style-chip');

    function updatePlannerSummary() {
 const d=[...allDestinations.values()].find(d=>d.title===planner.destination);
 document.getElementById('planner-days-display').textContent=planner.days+' ngày mong muốn';
 document.getElementById('planner-traveler-num').textContent=planner.travelers;
 document.getElementById('planner-summary-title').textContent=d?d.title:'Chưa có tour';
 document.getElementById('planner-summary-meta').textContent=d?d.duration+' · Giá khởi điểm, xác nhận gói và lịch ở bước tiếp theo':'Vui lòng thử lại khi có dữ liệu';
 document.getElementById('planner-total-price').textContent=d?money(d.price*planner.travelers):'—';
 document.getElementById('planner-per-person').textContent=d?money(d.price)+' / khách':'';
 document.getElementById('planner-eco-badge').textContent='Ước tính theo giá niêm yết';
}

    function setActiveStyleChip(styleName) {
      planner.style = styleName;
      styleChips.forEach(chip => {
        const active = chip.dataset.style === styleName;
        chip.classList.toggle('active', active);
        chip.classList.toggle('border-pine-900', active);
        chip.classList.toggle('bg-pine-900', active);
        chip.classList.toggle('text-brandlime', active);
        chip.classList.toggle('font-bold', active);
        chip.classList.toggle('border-crispborder', !active);
        chip.classList.toggle('bg-white', !active);
        chip.classList.toggle('text-slateink', !active);
        chip.classList.toggle('font-semibold', !active);
      });
      updatePlannerSummary();
    }

    function openPlannerModal(presetStyle = null, presetDestination = null) {
      if (presetDestination && destRates[presetDestination]) {
        planner.destination = presetDestination;
        destSelect.value = presetDestination;
      }
      if (presetStyle && styleMultipliers[presetStyle]) {
        setActiveStyleChip(presetStyle);
      } else {
        updatePlannerSummary();
      }
      openModal('planner-modal');
    }

    function stepTravelers(delta) {
      planner.travelers = Math.min(12, Math.max(1, planner.travelers + delta));
      updatePlannerSummary();
    }

    destSelect.addEventListener('change', (e) => {
      planner.destination = e.target.value;
      updatePlannerSummary();
    });

    daysSlider.addEventListener('input', (e) => {
      planner.days = parseInt(e.target.value, 10);
      updatePlannerSummary();
    });

    styleChips.forEach(chip => {
      chip.addEventListener('click', () => setActiveStyleChip(chip.dataset.style));
    });

    document.getElementById('planner-form').addEventListener('submit', (e) => {
      e.preventDefault();
      
      closeModal('planner-modal');
      e.target.reset();
      const selected=[...allDestinations.values()].find(d=>d.title===planner.destination);navigate(selected?'/tours/'+encodeURIComponent(selected.slug):'/tours');
    });

    document.getElementById('newsletter-form').addEventListener('submit', (e) => {
      e.preventDefault();
      const input = document.getElementById('newsletter-input');
      if (!input.value.trim()) return;
      navigate('/newsletter');
    });

    /* -----------------------------------------------------------------------
       9. CLEAN TOAST NOTIFICATIONS
    ----------------------------------------------------------------------- */
    function showToast(message) {
      const root = document.getElementById('toast-root');
      const toast = document.createElement('div');
      toast.className = 'pointer-events-auto bg-pine-900 text-white border border-brandlime/45 rounded-[10px] px-4 py-3.5 shadow-pine-deep flex items-center gap-3 text-sm transform translate-y-5 opacity-0 transition-all duration-300';
      toast.replaceChildren(dom`
        <span class="w-6 h-6 rounded-[6px] bg-brandlime text-pine-900 flex items-center justify-center font-extrabold text-xs shrink-0">✓</span>
        <span class="leading-snug font-medium">${message}</span>
      `);
      root.appendChild(toast);

      requestAnimationFrame(() => {
        toast.classList.remove('translate-y-5', 'opacity-0');
      });

      setTimeout(() => {
        toast.classList.add('translate-y-5', 'opacity-0');
        setTimeout(() => toast.remove(), 320);
      }, 4200);
    }
  
 const actions={openPlannerModal,openDestinationModal,closeModal,toggleMobileMenu,showToast,stepTravelers,goToStoryPage};
 function dispatch(el){
  const match=el.dataset.action?.match(/^(\w+)\((.*)\)$/);if(!match||!actions[match[1]])return;
  const args=match[2].trim()?match[2].split(',').map(s=>{s=s.trim();if(s==='false')return false;if(s==='true')return true;if(/^[-\d]+$/.test(s))return Number(s);return s.replace(/^['"]|['"]$/g,'');}):[];
  actions[match[1]](...args);
 }
 listen(root,'click',e=>{
  const tourLink=e.target.closest?.('[data-tour-slug]');if(tourLink)navigate('/tours/'+encodeURIComponent(tourLink.dataset.tourSlug));
  const el=e.target.closest?.('[data-action]');if(el)dispatch(el);
  const a=e.target.closest?.('a[href]');if(!a)return;
  const href=a.getAttribute('href');
  if(href.startsWith('#')){e.preventDefault();root.getElementById(href.slice(1))?.scrollIntoView({behavior:motion?'auto':'smooth'});}
  else if(href.startsWith('/')&&!e.ctrlKey&&!e.metaKey){e.preventDefault();navigate(href);}
 });
 listen(root,'keydown',e=>{if((e.key==='Enter'||e.key===' ')&&e.target.matches('[data-action][tabindex]')){e.preventDefault();dispatch(e.target);}});
 listen(root,'error',e=>{if(e.target.tagName==='IMG')e.target.style.opacity='0';},true);
 // Resolve anchors from the hero while retaining one document scroll surface.
 listen(globalThis.document,'click',e=>{const a=e.target.closest?.('.ht-scroll-cue');if(a){e.preventDefault();root.getElementById('destinations')?.scrollIntoView({behavior:motion?'auto':'smooth'});}});
 listen(root,'keydown',e=>{if(e.key!=='Tab')return;const modal=root.querySelector('.modal-backdrop.open');if(!modal)return;const nodes=[...modal.querySelectorAll('button,input,select,a[href],[tabindex="0"]')].filter(el=>!el.disabled&&el.getClientRects().length);const first=nodes[0],last=nodes.at(-1);if(e.shiftKey&&root.activeElement===first){e.preventDefault();last?.focus();}else if(!e.shiftKey&&root.activeElement===last){e.preventDefault();first?.focus();}});
 if(motion){root.querySelectorAll('.reveal-item').forEach(el=>el.classList.add('visible'));}
 return()=>{disposed=true;cleanups.forEach(fn=>fn());frames.forEach(globalThis.cancelAnimationFrame);timers.forEach(globalThis.clearTimeout);intervals.forEach(globalThis.clearInterval);revealObserver.disconnect();counterObserver.disconnect();mapResizeObserver?.disconnect();globalThis.document.body.style.overflow=previousOverflow;};
}
