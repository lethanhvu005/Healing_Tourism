import type { Tour, Activity, HomeOverview } from "../../../services/api/catalogApi";
export function mountReference(root: ShadowRoot, navigate: (path: string) => void, data: { tours: Tour[]; activities: Activity[]; overview?: HomeOverview; overviewError?: boolean }): () => void;
