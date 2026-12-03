import { safeImageUrl } from '../reference/safeDom';
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchActivities, fetchHomeOverview, fetchToursPage, type Tour, type Activity } from "../../../services/api/catalogApi";
import Header from "../../../components/layout/Header";
import ReferenceExperience from "../components/ReferenceExperience";
import QueryState from "../../../components/ui/QueryState";
import { useSiteContent, contentRead, type Entry, type PageData } from '../../content/api';
import { ContentBlocks } from '../../content/ContentBlocks';

const EMPTY_TOURS: Tour[] = [];
const EMPTY_ACTIVITIES: Activity[] = [];

export default function Home() {
  // The server supplies this public DB image before the catalog API completes.
  const [initialHeroImage] = useState(() => safeImageUrl(
    document.querySelector<HTMLLinkElement>('link[data-home-hero]')?.href));
  const siteContent = useSiteContent();
  const heroContent = siteContent.data?.data.find(row => row.slug === 'home-hero');
  const [activeSlide, setActiveSlide] = useState(0);
  const [visitedSlides, setVisitedSlides] = useState<number[]>([0]);
  const [loadedHeroIds, setLoadedHeroIds] = useState<string[]>([]);
  const [lastReadyHeroId, setLastReadyHeroId] = useState<string | null>(null);
  const [autoplay, setAutoplay] = useState(true);
  const [interacting, setInteracting] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [heroVisible, setHeroVisible] = useState(true);
  const [pageVisible, setPageVisible] = useState(true);
  const heroRef = useRef<HTMLElement>(null);
  const touchStart = useRef<number | null>(null);
  const selectedActivity = "";


  const toursQuery = useQuery({
    queryKey: ["tours", "featured", selectedActivity],
    queryFn: ({ signal }) => fetchToursPage({ pageSize: 6, activity: selectedActivity || undefined }, signal),
  });
  const overviewQuery = useQuery({
    queryKey: ["home", "overview"],
    queryFn: ({ signal }) => fetchHomeOverview(signal),
  });
  const banners = useQuery({ queryKey: ['content', 'banners'], queryFn: ({ signal }) => contentRead<PageData<Entry>>('entries/?kind=BANNER&pageSize=50', signal), enabled: toursQuery.isFetched });
  const activitiesQuery = useQuery({
    queryKey: ["activities", "home"],
    queryFn: ({ signal }) => fetchActivities(signal),
  });

  const tours = toursQuery.data?.items ?? EMPTY_TOURS;
  const activities = activitiesQuery.data ?? EMPTY_ACTIVITIES;
  const featuredTours = tours.slice(0, 4);
  const currentFeatured = featuredTours[activeSlide % Math.max(1, featuredTours.length)];
  const slideCount = featuredTours.length;
  const slideIndex = activeSlide % Math.max(1, slideCount);
  const visibleHeroId = currentFeatured && loadedHeroIds.includes(currentFeatured.id) ? currentFeatured.id : lastReadyHeroId;
  useEffect(() => {
    if (currentFeatured && loadedHeroIds.includes(currentFeatured.id)) setLastReadyHeroId(currentFeatured.id);
  }, [currentFeatured, loadedHeroIds]);
  useEffect(() => { setVisitedSlides(previous => previous.includes(slideIndex) ? previous : [...previous, slideIndex]); }, [slideIndex]);
  const changeSlide = (delta: number) => setActiveSlide(index => (index + delta + slideCount) % Math.max(1, slideCount));
  const motionPlaying = autoplay && !reducedMotion && heroVisible && pageVisible;
  const slidePlaying = motionPlaying && !interacting && slideCount > 1;

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => setHeroVisible(entry.isIntersecting && entry.intersectionRatio >= 0.5), { threshold: 0.5 });
    if (heroRef.current) observer.observe(heroRef.current);
    const updateVisibility = () => setPageVisible(!document.hidden);
    updateVisibility();
    document.addEventListener("visibilitychange", updateVisibility);
    return () => { observer.disconnect(); document.removeEventListener("visibilitychange", updateVisibility); };
  }, []);

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setReducedMotion(media.matches);
    update();
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, []);

  useEffect(() => {
    if (!slidePlaying) return;
    const timer = window.setInterval(() => {
      const bounds = heroRef.current?.getBoundingClientRect();
      if (document.hidden || !bounds || bounds.bottom < bounds.height / 2) return;
      setActiveSlide(index => (index + 1) % slideCount);
    }, 6000);
    return () => window.clearInterval(timer);
  }, [slidePlaying, slideCount, activeSlide]);

  return (
    <div className="home-editorial">
      {/* 1. Full-Screen Hero Container matching index.html + styles.css */}
      <section ref={heroRef} className={`ht-hero-frame ${motionPlaying ? "motion-playing" : "motion-paused"}`} aria-label="Hero Healing Tourism"
        onPointerDown={event => { if (event.pointerType === "touch") touchStart.current = event.clientX; }}
        onPointerCancel={() => { touchStart.current = null; }}
        onPointerUp={event => {
          if (event.pointerType === "touch" && touchStart.current !== null && Math.abs(event.clientX - touchStart.current) > 50) {
            changeSlide(event.clientX < touchStart.current ? 1 : -1);
          }
          touchStart.current = null;
        }}>
        <div className="ht-hero-bg" aria-hidden="true" />
        <div className="ht-hero-slides" aria-hidden="true">
          {toursQuery.isLoading && !featuredTours.length && initialHeroImage && (
            <img className="ht-hero-slide is-active ht-hero-preview" src={initialHeroImage}
              fetchPriority="high" alt="" decoding="async" />
          )}
          {featuredTours.map((tour, index) => (
            <img key={tour.id} className={`ht-hero-slide ${visibleHeroId ? tour.id === visibleHeroId ? "is-active" : "" : index === slideIndex ? "is-active" : ""}`}
              src={visitedSlides.includes(index) || index === slideIndex ? safeImageUrl(tour.coverImage?.url || tour.destination.heroImageUrl) || undefined : undefined}
              fetchPriority={index === slideIndex ? 'high' : 'low'}
              alt="" decoding="async"
              onLoad={() => setLoadedHeroIds(previous => previous.includes(tour.id) ? previous : [...previous, tour.id])}
              onError={event => { event.currentTarget.style.visibility = "hidden"; }} />
          ))}
        </div>
        <div className="ht-hero-shade" aria-hidden="true" />
        <div className="ht-hero-atmosphere" aria-hidden="true">
          <div className="ht-sunlight" />
          <div className="ht-horizon-mist" />
          <div className="ht-fireflies">{Array.from({ length: 10 }, (_, index) => <i key={index} style={{ left: `${8 + index * 9}%`, top: `${48 + (index * 13) % 44}%`, animationDelay: `${-index * 1.3}s`, animationDuration: `${8 + index % 4}s` }} />)}</div>
        </div>

        {/* Synchronized Global Header (S-curve Glassmorphic Notch Navbar) */}
        <Header variant="hero" />

        {/* Left Hero Content */}
        <div className="ht-hero-content">
          <div className="ht-hero-eyebrow">
            <span>EXPLORE</span>
            <span className="dot" aria-hidden="true">&bull;</span>
            <span>HEAL</span>
            <span className="dot" aria-hidden="true">&bull;</span>
            <span>DISCOVER</span>
          </div>

          <h1 className="ht-hero-title">
            {heroContent ? heroContent.title : <>Hành trình<br /><span className="ht-hero-accent">chữa lành</span> tự nhiên</>}
          </h1>

          <p className="ht-hero-desc">
            {heroContent ? heroContent.summary : <>Bỏ lại những vội vã, tìm về những miền xanh bình yên.<br /> Một hành trình mới, một nhịp sống chậm hơn.</>}
          </p>

          <div className="ht-hero-cta-wrap">
            <Link className="ht-btn-pill ht-btn-explore" to="/tours">
              <span className="ht-btn-label">Khám phá điểm đến</span>
              <span className="ht-btn-arrow-circle" aria-hidden="true">
                <svg width="14" height="14" viewBox="0 0 14 14" fill="none">
                  <path d="M3 7H11M11 7L7.5 3.5M11 7L7.5 10.5" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </span>
            </Link>
          </div>
        </div>

        {/* Floating Interactive Hotspot Pills */}
        <Link to="/tours?activity=mountain-trails" className="ht-hotspot ht-hotspot-mountains">
          <span className="ht-hotspot-pin" aria-hidden="true" />
          <span className="ht-hotspot-pill">Mountain Trails</span>
        </Link>

        <Link to="/tours?activity=crystal-clear-lakes" className="ht-hotspot ht-hotspot-lakes">
          <span className="ht-hotspot-pill">Crystal Clear Lakes</span>
          <span className="ht-hotspot-pin" aria-hidden="true" />
        </Link>

        <Link to="/tours?activity=cozy-campsites" className="ht-hotspot ht-hotspot-campsites">
          <span className="ht-hotspot-pill">Cozy Campsites</span>
          <span className="ht-hotspot-pin" aria-hidden="true" />
        </Link>

        {/* Bottom-Left Glassmorphic Stats Bar (Real PostgreSQL Counts) */}
        <div className="ht-stats-bar" aria-label="Thống kê hệ thống thực tế">
          <div className="ht-stat-item">
            <div className="ht-stat-top">
              <svg className="ht-stat-icon" width="21" height="17" viewBox="0 0 22 18" fill="none" aria-hidden="true">
                <path d="M1.5 16.5L8.5 4.5L13 12L15.5 8L20.5 16.5H1.5Z" stroke="#b9f27c" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
                <path d="M6.2 8.5L8.5 10L10.8 8.5" stroke="#b9f27c" strokeWidth="1.3" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <span className="ht-stat-number">{overviewQuery.data?.destinationCount ?? "…"}</span>
            </div>
            <div className="ht-stat-label">Destinations</div>
          </div>

          <div className="ht-stat-divider" aria-hidden="true" />

          <div className="ht-stat-item">
            <div className="ht-stat-top">
              <svg className="ht-stat-icon" width="20" height="17" viewBox="0 0 20 18" fill="none" aria-hidden="true">
                <circle cx="7.5" cy="5.5" r="3" stroke="#b9f27c" strokeWidth="1.5" />
                <path d="M2 15.5C2 12.7386 4.46243 10.5 7.5 10.5C10.5376 10.5 13 12.7386 13 15.5" stroke="#b9f27c" strokeWidth="1.5" strokeLinecap="round" />
                <circle cx="14" cy="6" r="2.2" stroke="#b9f27c" strokeWidth="1.4" />
                <path d="M14.5 10.8C16.6 11.1 18.2 12.8 18.2 15" stroke="#b9f27c" strokeWidth="1.4" strokeLinecap="round" />
              </svg>
              <span className="ht-stat-number">{toursQuery.isLoading ? "…" : (toursQuery.data?.meta.totalItems ?? tours.length)}</span>
            </div>
            <div className="ht-stat-label">Hành trình</div>
          </div>

          <div className="ht-stat-divider" aria-hidden="true" />

          <div className="ht-stat-item">
            <div className="ht-stat-top">
              <svg className="ht-stat-icon" width="18" height="17" viewBox="0 0 19 18" fill="none" aria-hidden="true">
                <path d="M9.5 1.8L11.85 6.55L17.1 7.32L13.3 11.02L14.2 16.25L9.5 13.78L4.8 16.25L5.7 11.02L1.9 7.32L7.15 6.55L9.5 1.8Z" stroke="#b9f27c" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <span className="ht-stat-number">{activitiesQuery.isLoading ? "…" : activities.length}</span>
            </div>
            <div className="ht-stat-label">Trải nghiệm</div>
          </div>
        </div>

        {/* Right Floating Glassmorphic Featured Card */}
        {currentFeatured && (
          <aside className="ht-feature-card" aria-label="Featured Tour"
            onMouseEnter={() => setInteracting(true)} onMouseLeave={event => setInteracting(event.currentTarget.matches(":focus-within"))}
            onFocus={() => setInteracting(true)} onBlur={event => { if (!event.currentTarget.contains(event.relatedTarget)) setInteracting(event.currentTarget.matches(":hover")); }}>
            <div key={`image-${currentFeatured.id}`} className="ht-card-thumb-wrap ht-slide-enter">
              <img
                src={safeImageUrl(currentFeatured.coverImage?.url || currentFeatured.destination.heroImageUrl) || undefined}
                decoding="async" loading="lazy"
                alt={currentFeatured.coverImage?.altText || currentFeatured.title}
                className="ht-card-thumb"
              />
              <Link to={`/tours/${currentFeatured.slug}`} className="ht-card-expand-btn" aria-label={`Xem chi tiết ${currentFeatured.title}`}>
                <svg width="11" height="11" viewBox="0 0 12 12" fill="none" aria-hidden="true">
                  <path d="M7.5 1.5H10.5V4.5M4.5 10.5H1.5V7.5M10.5 1.5L7 5M1.5 10.5L5 7" stroke="white" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </Link>
            </div>
            <div className="ht-card-body">
              <div key={currentFeatured.id} className="ht-slide-enter">
              <h2 className="ht-card-title">{currentFeatured.title}</h2>
              <div className="ht-card-location">
                <svg className="ht-pin-icon" width="11" height="13" viewBox="0 0 12 14" fill="none" aria-hidden="true">
                  <path d="M6 1C3.51472 1 1.5 3.01472 1.5 5.5C1.5 8.875 6 13 6 13C6 13 10.5 8.875 10.5 5.5C10.5 3.01472 8.48528 1 6 1ZM6 7.25C5.0335 7.25 4.25 6.4665 4.25 5.5C4.25 4.5335 5.0335 3.75 6 3.75C6.9665 3.75 7.75 4.5335 7.75 5.5C7.75 6.4665 6.9665 7.25 6 7.25Z" fill="white" fillOpacity="0.9" />
                </svg>
                <span>{currentFeatured.destination.name}, {currentFeatured.destination.province}</span>
              </div>
              <p className="ht-card-desc">{currentFeatured.summary}</p>
              </div>
              <div className="ht-card-dots" role="group" aria-label="Chọn hành trình nổi bật">
                {featuredTours.map((t, idx) => (
                  <button
                    key={t.id}
                    type="button"
                    aria-pressed={idx === slideIndex}
                    aria-label={`Hiển thị ${t.title}`}
                    className={`ht-dot-ind ${idx === activeSlide % featuredTours.length ? "active" : ""}`}
                    onClick={() => setActiveSlide(idx)}
                  />
                ))}
              </div>
            </div>
          </aside>
        )}
        {slideCount > 1 && <div className="ht-hero-controls" role="group" aria-label="Điều khiển slideshow">
          <span className="ht-slide-progress" aria-hidden="true"><span key={`${activeSlide}-${slidePlaying}`} style={{ animationPlayState: slidePlaying ? "running" : "paused" }} /></span>
          <button type="button" aria-label="Hành trình trước" onClick={() => changeSlide(-1)}>‹</button>
          <span className="ht-slide-count">{String(slideIndex + 1).padStart(2, "0")} / {String(slideCount).padStart(2, "0")}</span>
          <button type="button" aria-label="Hành trình tiếp theo" onClick={() => changeSlide(1)}>›</button>
          {!reducedMotion && <button type="button" className="ht-autoplay-button" aria-label={autoplay ? "Tạm dừng slideshow" : "Tự chuyển slideshow"} aria-pressed={!autoplay} onClick={() => setAutoplay(value => !value)}>{autoplay ? "Ⅱ" : "▷"}</button>}
        </div>}
        <a className="ht-scroll-cue" href="#destinations">Cuộn xuống khám phá <span aria-hidden="true">↓</span></a>
      </section>

      {banners.data?.data.map(banner => <section className="cms-banner detail-box" key={banner.id}>{banner.imageUrl && <img className="cms-cover" src={safeImageUrl(banner.imageUrl)} loading="lazy" decoding="async" alt={banner.title} />}<h2>{banner.title}</h2><p>{banner.summary}</p><ContentBlocks blocks={banner.blocks} /></section>)}
      <ReferenceExperience tours={tours} activities={activities} catalogStatus={toursQuery.isLoading ? 'loading' : toursQuery.isError ? 'error' : 'ready'}>
        <section slot="catalog-status" aria-label="Trạng thái hành trình">
          <div className="ht-container">
            {toursQuery.isLoading && <p role="status">Đang tải hành trình…</p>}
            <QueryState error={toursQuery.error as Error | null} empty={!toursQuery.isLoading && !toursQuery.error && tours.length === 0} onRetry={() => void toursQuery.refetch()} />
          </div>
        </section>
      </ReferenceExperience>
    </div>
  );
}
