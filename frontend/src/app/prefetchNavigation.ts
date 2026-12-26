import type { QueryClient } from "@tanstack/react-query";
import { fetchDestinations, fetchHomeOverview, fetchToursPage, fetchTourFilterOptions, type TourQueryParams } from "../services/api/catalogApi";
import { fetchCommunityPosts } from "../services/api/communityApi";
import { fetchGuides } from "../services/api/guidesApi";

const tourFilters: TourQueryParams = {
  q: "", destination: "", province: "", departureCity: "", activity: "", fitnessLevel: "",
  minPriceVnd: "", maxPriceVnd: "", durationBucket: "", date: "", minSeats: "", age: "",
  rating: "", availableOnly: "", guide: "", featured: "", sort: "popular", page: 1, pageSize: 12,
};
const guideFilters = { q: "", region: "", specialty: "", language: "", minRating: "", activeOnly: "", page: 1 };
const communityFilters = { tab: "latest" as const, topic: "", q: "", page: 1, postId: "" };

// Only fetch when the visitor indicates intent. Do not warm every route at once
// on a small free instance, and never prefetch another user's private data.
export function prefetchNavigation(qc: QueryClient, path: string, viewer: string | undefined) {
  switch (path) {
    case "/":
      void qc.prefetchQuery({ queryKey: ["home", "overview"], queryFn: ({ signal }) => fetchHomeOverview(signal) });
      break;
    case "/destinations":
      void import("../features/catalog/pages/DestinationsPage").catch(() => undefined);
      void qc.prefetchQuery({ queryKey: ["destinations"], queryFn: ({ signal }) => fetchDestinations(signal) });
      break;
    case "/tours":
      void import("../features/catalog/pages/ToursPage").catch(() => undefined);
      void qc.prefetchQuery({ queryKey: ["tours", tourFilters], queryFn: ({ signal }) => fetchToursPage(tourFilters, signal) });
      void qc.prefetchQuery({ queryKey: ["tour-filter-options"], queryFn: ({ signal }) => fetchTourFilterOptions(signal), staleTime: 60_000 });
      break;
    case "/guides":
      void import("../features/guides/pages/GuidesListPage").catch(() => undefined);
      void qc.prefetchQuery({ queryKey: ["guides", guideFilters], queryFn: ({ signal }) => fetchGuides({ ...guideFilters, pageSize: 12 }, signal) });
      break;
    case "/experiences":
      void import("../features/community/pages/ExperiencesPage").catch(() => undefined);
      if (viewer !== undefined) {
        void qc.prefetchQuery({ queryKey: ["private", viewer, "community-posts", communityFilters], queryFn: ({ signal }) => fetchCommunityPosts({ ...communityFilters, pageSize: 10 }, signal) });
      }
      break;
  }
}
