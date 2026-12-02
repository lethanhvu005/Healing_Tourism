import { useSiteContent } from '../../features/content/api';
import { safeImageUrl } from '../../utils/safeImageUrl';
import { useState } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { logoutUser } from "../../services/api/authBookingApi";
import { clearPrivateSessionCache, useAuthSession } from "../../services/api/queryKeys";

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

export default function Header({ variant = "solid" }: { variant?: "hero" | "solid" }) {
  const siteContent = useSiteContent();
  const brand = siteContent.data?.data.find(row => row.slug === 'brand');
  const [menuOpen, setMenuOpen] = useState(false);
  const { pathname } = useLocation();
  const qc = useQueryClient();
  const meQuery = useAuthSession();
  const user = meQuery.data;

  const logoutMut = useMutation({
    mutationFn: logoutUser,
    onSuccess: async () => {
      await clearPrivateSessionCache(qc, null);
      setMenuOpen(false);
    },
  });

  const isActive = (prefix: string) =>
    prefix === "/" ? pathname === "/" : pathname === prefix || pathname.startsWith(`${prefix}/`);

  const closeMenu = () => setMenuOpen(false);

  const navItems = (
    <>
      <li>
        <Link to="/" aria-current={isActive("/") ? "page" : undefined} className={`ht-nav-link ${isActive("/") ? "active" : ""}`} onClick={closeMenu}>
          Trang chủ
          {isActive("/") && <span className="ht-active-indicator" />}
        </Link>
      </li>
      <li>
        <Link to="/destinations" aria-current={isActive("/destinations") ? "page" : undefined} className={`ht-nav-link ${isActive("/destinations") ? "active" : ""}`} onClick={closeMenu}>
          Điểm đến
          {isActive("/destinations") && <span className="ht-active-indicator" />}
        </Link>
      </li>
      <li>
        <Link to="/tours" aria-current={isActive("/tours") ? "page" : undefined} className={`ht-nav-link ${isActive("/tours") ? "active" : ""}`} onClick={closeMenu}>
          Khám phá tour
          {isActive("/tours") && <span className="ht-active-indicator" />}
        </Link>
      </li>
      {([['/explore', 'Khám phá'], ['/activities', 'Trải nghiệm']] as const).map(([path, label]) => (
        <li key={path}><NavLink to={path} className={({ isActive }) => `ht-nav-link ${isActive ? 'active' : ''}`} onClick={closeMenu}>{label}</NavLink></li>
      ))}
      <li className="nav-search"><details><summary className="ht-nav-link">Tìm kiếm</summary><form action="/search" role="search">
        <label htmlFor={`header-search-${variant}`}>Tìm tour hoặc điểm đến</label><input id={`header-search-${variant}`} name="q" maxLength={200} placeholder="Bạn muốn đến đâu?" />
        <button type="submit" className="primary-button">Tìm hành trình</button>
      </form></details></li>
      {user ? (
        <>
          <li>
            <Link to="/favorites" aria-current={isActive("/favorites") ? "page" : undefined} className={`ht-nav-link ${isActive("/favorites") ? "active" : ""}`} onClick={closeMenu}>
              Yêu thích
              {isActive("/favorites") && <span className="ht-active-indicator" />}
            </Link>
          </li>
          <li>
            <Link to="/my-bookings" aria-current={isActive("/my-bookings") ? "page" : undefined} className={`ht-nav-link ${isActive("/my-bookings") ? "active" : ""}`} onClick={closeMenu}>
              Đơn của tôi
              {isActive("/my-bookings") && <span className="ht-active-indicator" />}
            </Link>
          </li>
          <li>
            <Link to="/profile" aria-current={isActive("/profile") ? "page" : undefined} className={`ht-nav-link ${isActive("/profile") ? "active" : ""}`} onClick={closeMenu}>
              {user.fullName || "Hồ sơ"}
              {isActive("/profile") && <span className="ht-active-indicator" />}
            </Link>
          </li>
          <li>
            <button type="button" className="ht-nav-link ht-nav-btn" onClick={() => logoutMut.mutate()}>
              Đăng xuất
            </button>
          </li>
        </>
      ) : (
        <>
          <li>
            <Link to="/login" aria-current={isActive("/login") ? "page" : undefined} className={`ht-nav-link ${isActive("/login") ? "active" : ""}`} onClick={closeMenu}>
              Đăng nhập
              {isActive("/login") && <span className="ht-active-indicator" />}
            </Link>
          </li>
          <li>
            <Link to="/register" aria-current={isActive("/register") ? "page" : undefined} className={`ht-nav-link ${isActive("/register") ? "active" : ""}`} onClick={closeMenu}>
              Đăng ký
              {isActive("/register") && <span className="ht-active-indicator" />}
            </Link>
          </li>
        </>
      )}
      {user && ['ADMIN', 'SUPER_ADMIN', 'STAFF'].includes(user.role) && <li>
        <Link to="/management" className="ht-nav-link" onClick={closeMenu}>
          Quản trị
        </Link>
      </li>}
    </>
  );

  if (variant === "hero") {
    return (
      <header className="ht-top-header">
        <Link to="/" className="ht-brand-logo" aria-label="Healing Tourism Home" onClick={closeMenu}>
          {brand?.imageUrl ? <img className="cms-brand-image" src={safeImageUrl(brand.imageUrl)} alt="" /> : <BrandMark />}
          <span className="ht-brand-text">{brand?.title || 'Healing Tourism'}</span>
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

        <Link to="/tours" className="ht-btn-pill ht-btn-plan">
          <span className="ht-btn-label">Lên kế hoạch</span>
          <span className="ht-btn-arrow-circle" aria-hidden="true">
            <svg width="13" height="13" viewBox="0 0 14 14" fill="none">
              <path d="M3 7H11M11 7L7.5 3.5M11 7L7.5 10.5" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </span>
        </Link>
      </header>
    );
  }

  return (
    <header className="site-header">
      <Link className="brand site-brand" to="/" onClick={closeMenu}>
        {brand?.imageUrl ? <img className="cms-brand-image" src={safeImageUrl(brand.imageUrl)} alt="" /> : <BrandMark />}
        <span>
          {brand?.title || <>Healing <strong>Tourism</strong></>}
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

      <nav id="site-navigation" className={`site-nav ${menuOpen ? "is-open" : ""}`} aria-label="Điều hướng chính">
        <ul className="site-nav-links">{navItems}</ul>
      </nav>

      <Link to="/tours" className="ht-btn-pill site-plan-cta" onClick={closeMenu}>
        <span>Lên kế hoạch</span>
        <span className="ht-btn-arrow-circle" aria-hidden="true">
          <svg width="12" height="12" viewBox="0 0 14 14" fill="none">
            <path d="M3 7H11M11 7L7.5 3.5M11 7L7.5 10.5" stroke="white" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </span>
      </Link>
    </header>
  );
}
