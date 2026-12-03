import type { Tour, Activity, HomeOverview } from "../../../services/api/catalogApi";
import type { Entry } from '../../content/api';
export function mountReference(root: ShadowRoot, navigate: (path: string) => void, data: { tours: Tour[]; activities: Activity[]; catalogStatus?: 'loading' | 'error' | 'ready'; overview?: HomeOverview; overviewError?: boolean; siteEntries?: Entry[] }): () => void;
