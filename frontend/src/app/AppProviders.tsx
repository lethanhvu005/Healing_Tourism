import type { PropsWithChildren } from "react";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 30_000 } } });
// Only public discovery data gets longer reuse. Auth/private keys retain
// their own freshness/invalidation rules.
queryClient.setQueryDefaults(["destinations"], { staleTime: 90_000, gcTime: 10 * 60_000 });
queryClient.setQueryDefaults(["guides"], { staleTime: 60_000, gcTime: 10 * 60_000 });
queryClient.setQueryDefaults(["home"], { staleTime: 60_000, gcTime: 10 * 60_000 });
queryClient.setQueryDefaults(["activities"], { staleTime: 90_000, gcTime: 10 * 60_000 });
queryClient.setQueryDefaults(["tours"], { staleTime: 30_000, gcTime: 10 * 60_000 });

export default function AppProviders({ children }: PropsWithChildren) {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>{children}</BrowserRouter>
    </QueryClientProvider>
  );
}

