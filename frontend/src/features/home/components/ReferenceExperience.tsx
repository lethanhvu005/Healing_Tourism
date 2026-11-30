import { useEffect, useRef, type PropsWithChildren } from "react";
import { useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { fetchHomeOverview, type Tour, type Activity } from "../../../services/api/catalogApi";
import markup from "../reference/reference.html?raw";
import styles from "../reference/generated.css?raw";
import { mountReference } from "../reference/referenceRuntime";

/** Isolate the supplied design from legacy global nav/footer/CSS rules, without an iframe. */
export default function ReferenceExperience({ children, tours, activities }: PropsWithChildren<{ tours: Tour[]; activities: Activity[] }>) {
  const hostRef = useRef<HTMLDivElement>(null);
  const navigate = useNavigate();
  const overview = useQuery({ queryKey: ["home", "overview"], queryFn: ({ signal }) => fetchHomeOverview(signal) });

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const root = host.shadowRoot ?? host.attachShadow({ mode: "open" });
    // This markup is a checked-in design asset, never user or API HTML.
    root.innerHTML = `<style>${styles}</style>${markup}`;
    const dispose = mountReference(root, navigate, { tours, activities, overview: overview.data, overviewError: overview.isError });
    return () => {
      dispose();
      root.replaceChildren();
    };
  }, [navigate, tours, activities, overview.data, overview.isError]);

  return <div ref={hostRef} className="home-reference">{children}</div>;
}
