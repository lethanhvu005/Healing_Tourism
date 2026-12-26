import { useState } from "react";
import type { AuthUser } from "../../services/api/authBookingApi";
import { safeImageUrl } from "../../utils/safeImageUrl";

type Person = { id: string; fullName?: string; avatarUrl?: string };

export default function UserAvatar({ person, viewer, size = 30, alt = "" }: {
  person?: Person | null;
  viewer?: AuthUser | null;
  size?: number;
  alt?: string;
}) {
  const [failed, setFailed] = useState("");
  const self = viewer && person?.id === viewer.id ? viewer : null;
  const url = safeImageUrl(self?.avatarUrl || person?.avatarUrl);
  const privateUrl = url && new URL(url).pathname === "/api/v1/auth/me/avatar/";
  const style = { width: size, height: size };
  if (url && (self || !privateUrl) && failed !== url) {
    return <img className="ht-user-avatar" style={style} width={size} height={size} alt={alt}
      src={url} onError={() => setFailed(url)} />;
  }
  const name = (self?.fullName || person?.fullName || "HT").trim();
  const parts = name.split(/\s+/);
  const initials = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : name.slice(0, 2);
  return <span className="ht-user-avatar" style={style} aria-hidden="true">{initials.toUpperCase()}</span>;
}
