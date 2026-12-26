import { useQuery, type QueryClient } from "@tanstack/react-query";
import { fetchMe, type AuthUser } from "./authBookingApi";

export const AUTH_ME_QUERY_KEY = ["auth", "me"] as const;

export const privateQueryKeys = {
  root: () => ["private"] as const,
  myBookings: (userId: string) => ["private", userId, "my-bookings"] as const,
  booking: (userId: string, bookingId: string) => ["private", userId, "booking", bookingId] as const,
  favorites: (userId: string) => ["private", userId, "favorites"] as const,
  quote: (userId: string, departureId: string, guestAge: number) =>
    ["private", userId, "quote", departureId, guestAge] as const,
};

export async function clearPrivateSessionCache(qc: QueryClient, nextUser?: AuthUser | null): Promise<void> {
  await qc.cancelQueries({ queryKey: privateQueryKeys.root() });
  qc.removeQueries({ queryKey: privateQueryKeys.root() });
  if (nextUser !== undefined) {
    qc.setQueryData(AUTH_ME_QUERY_KEY, nextUser);
  }
  await qc.invalidateQueries({ queryKey: AUTH_ME_QUERY_KEY });
}

export function useAuthSession({ refetchOnMount = true } = {}) {
  return useQuery({
    queryKey: AUTH_ME_QUERY_KEY,
    queryFn: fetchMe,
    retry: false,
    staleTime: 30_000,
    refetchOnMount,
  });
}

