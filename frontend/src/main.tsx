import { StrictMode } from "react"
import { createRoot } from "react-dom/client"
import { BrowserRouter } from "react-router-dom"
import { QueryClient } from "@tanstack/react-query"
import { PersistQueryClientProvider } from "@tanstack/react-query-persist-client"
import { createSyncStoragePersister } from "@tanstack/query-sync-storage-persister"

import "./index.css"
import App from "./App.tsx"
import { ThemeProvider } from "@/components/theme-provider.tsx"
import { AuthProvider } from "@/contexts/auth-context"

const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            retry: 1,
            refetchOnWindowFocus: false,
            // Job postings do not change minute to minute, and the backend
            // caches them for 15 minutes anyway. Without this every mount
            // refetches and the list flashes skeletons for no new data.
            staleTime: 5 * 60 * 1000,
            // Long enough that a restored cache is still around to serve the
            // first paint after a reload.
            gcTime: 24 * 60 * 60 * 1000,
        },
    },
})

/**
 * The cache survives a page reload.
 *
 * Without this the cache is memory-only, so every refresh starts from empty
 * and the user watches skeletons for data we already had. Restored entries are
 * still revalidated in the background, so nothing is served stale for long.
 */
const persister = createSyncStoragePersister({
    storage: window.localStorage,
    key: "interbyu.query-cache",
})

createRoot(document.getElementById("root")!).render(
    <StrictMode>
        <ThemeProvider>
            <BrowserRouter>
                <AuthProvider>
                    <PersistQueryClientProvider
                        client={queryClient}
                        persistOptions={{
                            persister,
                            maxAge: 24 * 60 * 60 * 1000,
                            dehydrateOptions: {
                                shouldDehydrateQuery: (query) => {
                                    // Never restore a live interview from disk:
                                    // the turn on screen must come from the
                                    // server, not from whatever was cached
                                    // before the last answer was submitted.
                                    const root = query.queryKey[0]
                                    if (root === "interview") return false
                                    return query.state.status === "success"
                                },
                            },
                        }}
                    >
                        <App />
                    </PersistQueryClientProvider>
                </AuthProvider>
            </BrowserRouter>
        </ThemeProvider>
    </StrictMode>
)
