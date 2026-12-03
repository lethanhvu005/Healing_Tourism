import { useEffect, useRef, type PropsWithChildren } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchHomeOverview, type Tour, type Activity } from "../../../services/api/catalogApi";
import { mountReferenceShell } from "../reference/safeDom";
import styles from "../reference/generated.css?raw";
import { mountReference } from "../reference/referenceRuntime";
import { useSiteContent } from '../../content/api';

/** Isolate the supplied design from legacy global nav/footer/CSS rules, without an iframe. */
export default function ReferenceExperience({ children, tours, activities, catalogStatus }: PropsWithChildren<{ tours: Tour[]; activities: Activity[]; catalogStatus: 'loading' | 'error' | 'ready' }>) {
  const hostRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const site = useSiteContent();
  const overview = useQuery({ queryKey: ["home", "overview"], queryFn: ({ signal }) => fetchHomeOverview(signal) });

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const root = host.shadowRoot ?? host.attachShadow({ mode: "open" });
    mountReferenceShell(root, styles);
    const dispose = mountReference(root, navigate, { tours, activities, catalogStatus, overview: overview.data, overviewError: overview.isError, siteEntries: site.data?.data });
    return () => {
      dispose();
      root.replaceChildren();
    };
  }, [navigate, tours, activities, catalogStatus, overview.data, overview.isError, site.data]);

  return <div ref={hostRef} className="home-reference">{children}</div>;
}
