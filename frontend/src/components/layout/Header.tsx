import { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { prefetchNavigation } from "../../app/prefetchNavigation";
import { useSiteContent } from "../../features/content/api";
import { safeImageUrl } from "../../utils/safeImageUrl";
import { useAuthSession } from "../../services/api/queryKeys";
import HeaderSearchBar from "./HeaderSearchBar";
import UserProfileDropdown from "./UserProfileDropdown";
import "./header.css";

function BrandMark() {
  return (
    <svg className="ht-logo-icon" width="44" height="26" viewBox="0 0 46 27" fill="none" aria-hidden="true">
      <path d="M2 24.5L13.5 7.5L18.5 14.5L24.5 4.5L43.5 24.5H36.8L24.5 11.2L21.5 15.8L25.5 20.5L22.5 24.5L18.2 19.2L13.5 13.2L6.2 24.5H2Z" fill="currentColor" />
      <path d="M24.5 4.5L28.5 13.5L25.8 15.8L24.5 11.2L21.8 15.2L19.5 12.2L24.5 4.5Z" fill="currentColor" fillOpacity="0.9" />
      <path d="M27.5 16.5L33.5 24.5H28.8L25.5 19.5L27.5 16.5Z" fill="currentColor" />
      <path d="M13.5 15.8L17.2 21.2L14.5 24.5L11.2 19.2L13.5 15.8Z" fill="currentColor" fillOpacity="0.85" />
    </svg>
  );
}

const NAV_LINKS = [
  { to: "/", label: "Trang chủ" },
  { to: "/destinations", label: "Điểm đến" },
  { to: "/tours", label: "Khám phá tour" },
  { to: "/experiences", label: "Trải nghiệm" },
  { to: "/guides", label: "Hướng dẫn viên" },
] as const;

export default function Header({ variant = "solid" }: { variant?: "hero" | "solid" }) {
  const qc = useQueryClient();
  const siteContent = useSiteContent();
  const brand = siteContent.data?.data.find((row) => row.slug === "brand");
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const meQuery = useAuthSession();
  const user = meQuery.data;

  const isActive = (prefix: string) =>
    prefix === "/" ? pathname === "/" : pathname === prefix || pathname.startsWith(`${prefix}/`);

  const closeMenu = () => setMenuOpen(false);

  const navItems = NAV_LINKS.map((item) => {
    const active = isActive(item.to);
    return (
      <li key={item.to}>
        <Link
          to={item.to}
          aria-current={active ? "page" : undefined}
          className={`ht-nav-link ${active ? "active" : ""}`}
          onClick={closeMenu}
          onPointerEnter={() => { if (!active) prefetchNavigation(qc, item.to, meQuery.isSuccess ? user?.id ?? "guest" : undefined); }}
          onFocus={() => { if (!active) prefetchNavigation(qc, item.to, meQuery.isSuccess ? user?.id ?? "guest" : undefined); }}
          onPointerDown={() => { if (!active) prefetchNavigation(qc, item.to, meQuery.isSuccess ? user?.id ?? "guest" : undefined); }}
        >
          {item.label}
          {active && <span className="ht-active-indicator" />}
        </Link>
      </li>
    );
  });

  if (variant === "hero") {
    return (
      <header className="ht-top-header">
        <Link to="/" className="ht-brand-logo" aria-label="Healing Tourism Home" onClick={closeMenu}>
          {brand?.imageUrl ? <img className="cms-brand-image" src={safeImageUrl(brand.imageUrl)} alt="" /> : <BrandMark />}
          <span className="ht-brand-text">{brand?.title || "Healing Tourism"}</span>
        </Link>

        <button
          type="button"
          className="ht-mobile-toggle"
          aria-expanded={menuOpen}
          aria-controls="home-navigation"
          onClick={() => setMenuOpen(!menuOpen)}
        >
          {menuOpen ? "Đóng ✕" : "Menu ☰"}
        </button>

        <div id="home-navigation" className={`ht-nav-notch-wrapper ${menuOpen ? "is-open" : ""}`}>
          <nav className="ht-nav-notch" aria-label="Điều hướng chính">
            <ul className="ht-nav-links">{navItems}</ul>
          </nav>
          <svg className="ht-nav-notch-border" viewBox="0 0 480 54" preserveAspectRatio="none" aria-hidden="true">
            <defs>
              <linearGradient id="htNotchStroke" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor="rgba(255,255,255,0.0)" />
                <stop offset="10%" stopColor="rgba(255,255,255,0.18)" />
                <stop offset="22%" stopColor="rgba(255,255,255,0.34)" />
                <stop offset="50%" stopColor="rgba(255,255,255,0.42)" />
                <stop offset="78%" stopColor="rgba(255,255,255,0.34)" />
                <stop offset="90%" stopColor="rgba(255,255,255,0.18)" />
                <stop offset="100%" stopColor="rgba(255,255,255,0.0)" />
              </linearGradient>
            </defs>
            <path
              d="M 0,0.5 C 28,0.5 44,51.5 80,51.5 L 400,51.5 C 436,51.5 452,0.5 480,0.5"
              fill="none"
              stroke="url(#htNotchStroke)"
              strokeWidth="1.2"
            />
          </svg>
        </div>

        <div className="ht-hero-tools">
          <HeaderSearchBar variant="hero" onNavigate={closeMenu} />
          <UserProfileDropdown user={user} variant="hero" onNavigate={closeMenu} />
        </div>
      </header>
    );
  }

  return (
    <header className="site-header">
      <Link className="brand site-brand" to="/" onClick={closeMenu}>
        {brand?.imageUrl ? <img className="cms-brand-image" src={safeImageUrl(brand.imageUrl)} alt="" /> : <BrandMark />}
        <span>
          {brand?.title || (
            <>
              Healing <strong>Tourism</strong>
            </>
          )}
        </span>
      </Link>

      <button
        type="button"
        className="site-mobile-toggle"
        aria-expanded={menuOpen}
        aria-controls="site-navigation"
        onClick={() => setMenuOpen(!menuOpen)}
      >
        {menuOpen ? "Đóng ✕" : "Menu ☰"}
      </button>

      <div id="site-navigation" className={`site-header-main ${menuOpen ? "is-open" : ""}`}>
        <nav className="site-nav" aria-label="Điều hướng chính">
          <ul className="site-nav-links">{navItems}</ul>
        </nav>

        <div className="site-header-tools">
          <HeaderSearchBar variant="solid" onNavigate={closeMenu} />
          <UserProfileDropdown user={user} variant="solid" onNavigate={closeMenu} />
        </div>
      </div>
    </header>
  );
}

