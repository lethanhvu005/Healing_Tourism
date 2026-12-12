import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Search, X } from "lucide-react";
import { fetchGlobalSearch, type GlobalSearchResult } from "../../services/api/searchApi";

interface HeaderSearchBarProps {
  variant?: "hero" | "solid";
  onNavigate?: () => void;
}

export default function HeaderSearchBar({ variant = "solid", onNavigate }: HeaderSearchBarProps) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<GlobalSearchResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const inputId = `header-global-search-${variant}`;

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults(null);
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    setLoading(true);
    const timer = window.setTimeout(async () => {
      try {
        const data = await fetchGlobalSearch(trimmed, controller.signal);
        setResults(data);
        setOpen(true);
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setResults(null);
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      }
    }, 300);

    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [open]);

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = query.trim();
    setOpen(false);
    onNavigate?.();
    navigate(trimmed ? `/search?q=${encodeURIComponent(trimmed)}` : "/search");
  };

  const hasAny =
    results &&
    (results.tours.length > 0 ||
      results.destinations.length > 0 ||
      results.guides.length > 0 ||
      results.communityPosts.length > 0);

  const closeAll = () => {
    setOpen(false);
    onNavigate?.();
  };

  return (
    <div ref={containerRef} className={`ht-search-bar ${variant === "hero" ? "is-hero" : ""}`}>
      <form className="ht-search-form" role="search" onSubmit={handleSubmit}>
        <label htmlFor={inputId} className="sr-only">
          Tìm tour, địa điểm, hướng dẫn viên
        </label>
        <Search size={15} className="ht-search-icon" aria-hidden="true" />
        <input
          id={inputId}
          type="search"
          className="ht-search-input"
          value={query}
          maxLength={200}
          placeholder="Tìm tour, địa điểm, hướng dẫn viên..."
          autoComplete="off"
          onFocus={() => {
            if (query.trim().length >= 2) setOpen(true);
          }}
          onChange={(e) => setQuery(e.target.value)}
        />
        {query && (
          <button
            type="button"
            className="ht-search-clear"
            aria-label="Xóa từ khóa tìm kiếm"
            onClick={() => {
              setQuery("");
              setResults(null);
              setOpen(false);
            }}
          >
            <X size={14} aria-hidden="true" />
          </button>
        )}
      </form>

      {open && query.trim().length >= 2 && (
        <div className="ht-search-popover" role="region" aria-label="Gợi ý tìm kiếm">
          {loading && <p className="ht-search-status">Đang tìm kiếm…</p>}
          {!loading && !hasAny && <p className="ht-search-status">Không có gợi ý phù hợp với &ldquo;{query.trim()}&rdquo;.</p>}
          {!loading && results && hasAny && (
            <>
              {results.tours.length > 0 && (
                <div className="ht-search-group">
                  <p className="ht-search-group-title">Tour du lịch</p>
                  {results.tours.slice(0, 3).map((tour) => (
                    <Link key={tour.id} to={`/tours/${tour.slug}`} className="ht-search-item" onClick={closeAll}>
                      <span>{tour.title}</span>
                      <small>{tour.destination?.name}</small>
                    </Link>
                  ))}
                </div>
              )}
              {results.destinations.length > 0 && (
                <div className="ht-search-group">
                  <p className="ht-search-group-title">Điểm đến</p>
                  {results.destinations.slice(0, 3).map((dest) => (
                    <Link key={dest.id} to={`/destinations/${dest.slug}`} className="ht-search-item" onClick={closeAll}>
                      <span>{dest.name}</span>
                      <small>{dest.province}</small>
                    </Link>
                  ))}
                </div>
              )}
              {results.guides.length > 0 && (
                <div className="ht-search-group">
                  <p className="ht-search-group-title">Hướng dẫn viên</p>
                  {results.guides.slice(0, 3).map((guide) => (
                    <Link key={guide.id} to={`/guides/${guide.slug}`} className="ht-search-item" onClick={closeAll}>
                      <span>{guide.fullName}</span>
                      {guide.title && <small>{guide.title}</small>}
                    </Link>
                  ))}
                </div>
              )}
              {results.communityPosts.length > 0 && (
                <div className="ht-search-group">
                  <p className="ht-search-group-title">Bài viết trải nghiệm</p>
                  {results.communityPosts.slice(0, 3).map((post) => (
                    <Link
                      key={post.id}
                      to={`/experiences?q=${encodeURIComponent(post.title)}`}
                      className="ht-search-item"
                      onClick={closeAll}
                    >
                      <span>{post.title}</span>
                      <small>{post.author?.fullName}</small>
                    </Link>
                  ))}
                </div>
              )}
            </>
          )}
          <Link
            to={`/search?q=${encodeURIComponent(query.trim())}`}
            className="ht-search-all-link"
            onClick={closeAll}
          >
            Xem tất cả kết quả cho &ldquo;{query.trim()}&rdquo; →
          </Link>
        </div>
      )}
    </div>
  );
}
