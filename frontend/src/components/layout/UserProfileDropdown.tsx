import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Bell,
  Bookmark,
  Briefcase,
  ChevronDown,
  Compass,
  FileText,
  Heart,
  LogOut,
  ShieldCheck,
  Ticket,
  User as UserIcon,
} from "lucide-react";
import { logoutUser, type AuthUser } from "../../services/api/authBookingApi";
import { clearPrivateSessionCache } from "../../services/api/queryKeys";
import { safeImageUrl } from "../../utils/safeImageUrl";

interface UserProfileDropdownProps {
  user: AuthUser | null | undefined;
  variant?: "hero" | "solid";
  onNavigate?: () => void;
}

function getInitials(user: AuthUser): string {
  const source = (user.fullName || user.email || "HT").trim();
  const parts = source.split(/\s+/).filter(Boolean);
  if (parts.length >= 2) {
    return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
  }
  return source.slice(0, 2).toUpperCase();
}

export default function UserProfileDropdown({ user, variant = "solid", onNavigate }: UserProfileDropdownProps) {
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const qc = useQueryClient();

  const logoutMut = useMutation({
    mutationFn: logoutUser,
    onSuccess: async () => {
      setOpen(false);
      await clearPrivateSessionCache(qc, null);
      void qc.invalidateQueries({ queryKey: ["community-posts"] });
      onNavigate?.();
    },
  });

  useEffect(() => {
    if (!open) return;
    const handleOutside = (event: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKey = (event: globalThis.KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("keydown", handleKey);
    };
  }, [open]);

  if (!user) {
    return (
      <div className={`ht-user-menu ${variant === "hero" ? "is-hero" : ""}`}>
        <div className="ht-auth-links">
          <Link to="/login" className="ht-auth-btn ht-auth-btn-ghost" onClick={onNavigate}>
            Đăng nhập
          </Link>
          <Link to="/register" className="ht-auth-btn ht-auth-btn-primary" onClick={onNavigate}>
            Đăng ký
          </Link>
        </div>
      </div>
    );
  }

  const displayName = user.fullName?.trim() || user.email;
  const avatarSrc = safeImageUrl(user.avatarUrl);
  const canManage = ["ADMIN", "SUPER_ADMIN", "STAFF"].includes(user.role);
  const canPartner = ["PARTNER", "ADMIN", "SUPER_ADMIN"].includes(user.role);

  const focusMenuItem = (index: number) => {
    const items = menuRef.current?.querySelectorAll<HTMLElement>('[role="menuitem"]');
    if (!items || items.length === 0) return;
    const wrapped = ((index % items.length) + items.length) % items.length;
    items[wrapped]?.focus();
  };

  const handleTriggerKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (event.key === "ArrowDown" || event.key === "Enter" || event.key === " ") {
      if (event.key === "ArrowDown") {
        event.preventDefault();
        setOpen(true);
        requestAnimationFrame(() => focusMenuItem(0));
      }
    }
  };

  const handleMenuKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    const items = Array.from(menuRef.current?.querySelectorAll<HTMLElement>('[role="menuitem"]') || []);
    if (items.length === 0) return;
    const activeIndex = items.indexOf(document.activeElement as HTMLElement);

    if (event.key === "ArrowDown") {
      event.preventDefault();
      focusMenuItem(activeIndex + 1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      focusMenuItem(activeIndex <= 0 ? items.length - 1 : activeIndex - 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      focusMenuItem(0);
    } else if (event.key === "End") {
      event.preventDefault();
      focusMenuItem(items.length - 1);
    } else if (event.key === "Tab") {
      setOpen(false);
    }
  };

  const handleItemClick = () => {
    setOpen(false);
    onNavigate?.();
  };

  return (
    <div ref={containerRef} className={`ht-user-menu ${variant === "hero" ? "is-hero" : ""}`}>
      <button
        ref={triggerRef}
        type="button"
        className="ht-user-trigger"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label={`Tài khoản ${displayName}`}
        onClick={() => setOpen((prev) => !prev)}
        onKeyDown={handleTriggerKeyDown}
      >
        {avatarSrc ? (
          <img className="ht-user-avatar" src={avatarSrc} alt="" width={30} height={30} />
        ) : (
          <span className="ht-user-avatar" aria-hidden="true">
            {getInitials(user)}
          </span>
        )}
        <span className="ht-user-name">{displayName}</span>
        <ChevronDown size={15} className="ht-user-chevron" aria-hidden="true" />
      </button>

      {open && (
        <div
          ref={menuRef}
          role="menu"
          aria-label="Menu tài khoản"
          className="ht-user-dropdown is-open"
          onKeyDown={handleMenuKeyDown}
        >
          <div className="ht-user-dropdown-header">
            <strong>{displayName}</strong>
            <small>{user.email}</small>
          </div>

          <Link to="/favorites" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <Heart size={16} aria-hidden="true" />
            <span>Điểm đến yêu thích</span>
          </Link>
          <Link to="/my-bookings" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <Ticket size={16} aria-hidden="true" />
            <span>Đơn của tôi</span>
          </Link>
          <Link to="/profile" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <UserIcon size={16} aria-hidden="true" />
            <span>Hồ sơ cá nhân</span>
          </Link>
          <Link to="/guides/me" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <Compass size={16} aria-hidden="true" />
            <span>Hồ sơ hướng dẫn viên</span>
          </Link>
          <Link to="/my-posts" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <FileText size={16} aria-hidden="true" />
            <span>Bài viết của tôi</span>
          </Link>
          <Link to="/saved-posts" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <Bookmark size={16} aria-hidden="true" />
            <span>Bài viết đã lưu</span>
          </Link>
          <Link to="/inbox" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
            <Bell size={16} aria-hidden="true" />
            <span>Thông báo</span>
          </Link>

          {canManage && (
            <Link to="/management" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
              <ShieldCheck size={16} aria-hidden="true" />
              <span>Quản trị</span>
            </Link>
          )}

          {canPartner && (
            <Link to="/partner" role="menuitem" className="ht-dropdown-item" onClick={handleItemClick}>
              <Briefcase size={16} aria-hidden="true" />
              <span>Cổng đối tác</span>
            </Link>
          )}

          <div className="ht-dropdown-divider" role="separator" />

          <button
            type="button"
            role="menuitem"
            className="ht-dropdown-item ht-dropdown-logout"
            disabled={logoutMut.isPending}
            onClick={() => logoutMut.mutate()}
          >
            <LogOut size={16} aria-hidden="true" />
            <span>Đăng xuất</span>
          </button>
        </div>
      )}
    </div>
  );
}
