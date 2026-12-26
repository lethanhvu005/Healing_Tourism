import { useEffect, useRef, useState } from "react";
import { safeImageUrl } from "../../../utils/safeImageUrl";

// The build emits URLs only. Images are downloaded when the browser selects a candidate.
const files = import.meta.glob<string>("../generated/*.webp", {
  eager: true, query: "?url", import: "default",
});

function variants(src: string, panorama: boolean) {
  const { pathname, search, origin } = new URL(src, location.origin);
  if (search) return undefined;
  if (/^\/api\/v1\/catalog\/images\/[a-f\d-]+\/$/i.test(pathname)) {
    return [400, 640, 960].map(w => `${origin === location.origin ? pathname : origin + pathname}?w=${w} ${w}w`).join(", ");
  }
  if (origin === location.origin && pathname === "/assets/son-tra/cay-da-tan-la-960w.webp") {
    return [480, 960, 1276].map(width => `/assets/son-tra/cay-da-tan-la-${width}w.webp ${width}w`).join(", ");
  }
  const asset = pathname.match(/^\/assets\/([\w-]+)\.jpg$/)?.[1];
  if (!asset) return undefined;
  const name = panorama ? `panorama-${asset}` : asset;
  return (panorama ? [800, 1600, 2400] : [400, 640, 960]).flatMap(width => {
    const url = files[`../generated/${name}-${width}.webp`];
    return url ? [`${url} ${width}w`] : [];
  }).join(", ") || undefined;
}

type ImageProps = {
  src?: string;
  alt: string;
  sizes: string;
  panorama?: boolean;
  eager?: boolean;
  className?: string;
};

export default function CatalogImage({ src, alt, sizes, panorama = false, eager = false, className }: ImageProps) {
  const url = safeImageUrl(src);
  const ref = useRef<HTMLImageElement>(null);
  const [nearby, setNearby] = useState(false);
  const ready = panorama || eager || nearby || typeof IntersectionObserver === "undefined";
  // Native lazy-loading can start the whole catalogue on a narrow screen.
  // Reserve the image box, then request the next row before it scrolls into view.
  useEffect(() => {
    if (ready || !ref.current) return;
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) setNearby(true);
    }, { rootMargin: "360px 0px" });
    observer.observe(ref.current);
    return () => observer.disconnect();
  }, [ready, url]);
  // Keep the original available when a derivative is missing or cannot be decoded.
  const [failedVariant, setFailedVariant] = useState("");
  const [failedOriginal, setFailedOriginal] = useState("");
  if (!url || failedOriginal === url) return null;
  const srcSet = !ready || failedVariant === url ? undefined : variants(url, panorama);
  return (
    <img
      ref={ref}
      className={className}
      alt={alt}
      style={ready ? undefined : { visibility: "hidden" }}
      width={panorama ? 1600 : 640}
      height={panorama ? 400 : 360}
      decoding="async"
      loading={panorama || eager ? "eager" : "lazy"}
      fetchPriority={panorama ? "high" : "auto"}
      sizes={srcSet && sizes}
      srcSet={srcSet}
      src={ready ? url : undefined}
      onError={() => srcSet ? setFailedVariant(url) : setFailedOriginal(url)}
    />
  );
}

