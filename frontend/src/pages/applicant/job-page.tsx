import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getAllCountries } from "@/services/helpers";
import {
    getJob,
    recordInteraction,
    saveJob,
    searchJobs,
    unsaveJob,
} from "@/services/job-service";
import { useAuth } from "@/contexts/auth-context";
import { toApiError } from "@/services/api-client";
import type { JobDetail, JobFilters } from "@/types/job";
import { JobFiltersBar } from "./job-filters";
import { JobList } from "./job-list";
import { JobDetailPanel } from "./job-detail";

/** Filters live in the URL so a search is shareable and survives a refresh. */
function readFilters(params: URLSearchParams): JobFilters {
    return {
        q: params.get("q") ?? "",
        country: params.get("country") ?? "",
        employmentType: (params.get("employment_type") ?? "") as JobFilters["employmentType"],
        experience: (params.get("experience") ?? "") as JobFilters["experience"],
        datePosted: (params.get("date_posted") ?? "") as JobFilters["datePosted"],
        remoteOnly: params.get("remote") === "1",
        page: Math.max(1, Number(params.get("page") ?? 1) || 1),
    };
}

function writeFilters(filters: JobFilters): URLSearchParams {
    const params = new URLSearchParams();
    if (filters.q) params.set("q", filters.q);
    if (filters.country) params.set("country", filters.country);
    if (filters.employmentType) params.set("employment_type", filters.employmentType);
    if (filters.experience) params.set("experience", filters.experience);
    if (filters.datePosted) params.set("date_posted", filters.datePosted);
    if (filters.remoteOnly) params.set("remote", "1");
    if (filters.page > 1) params.set("page", String(filters.page));
    return params;
}

export default function JobPage() {
    const [searchParams, setSearchParams] = useSearchParams();
    const navigate = useNavigate();
    const queryClient = useQueryClient();
    const { isAuthenticated, isConfigured, login } = useAuth();

    const filters = useMemo(() => readFilters(searchParams), [searchParams]);
    const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
    const [notice, setNotice] = useState<string | null>(null);

    const { data: countries = [], isLoading: isLoadingCountries } = useQuery({
        queryKey: ["countries"],
        queryFn: getAllCountries,
        staleTime: Infinity,
    });

    const {
        data: results,
        isLoading: isLoadingJobs,
        isFetching,
        error: searchError,
    } = useQuery({
        queryKey: ["jobs", filters],
        queryFn: () => searchJobs(filters),
        placeholderData: keepPreviousData,
    });

    const jobs = results?.items ?? [];

    // Derive selection from the list rather than storing a whole job object,
    // which previously caused the effect to depend on what it was setting.
    const effectiveJobId = useMemo(() => {
        if (selectedJobId && jobs.some((job) => job.id === selectedJobId)) {
            return selectedJobId;
        }
        return jobs[0]?.id ?? null;
    }, [selectedJobId, jobs]);

    const { data: job, isLoading: isLoadingDetail } = useQuery({
        queryKey: ["job", effectiveJobId],
        queryFn: () => getJob(effectiveJobId as string),
        enabled: Boolean(effectiveJobId),
        placeholderData: keepPreviousData,
    });

    useEffect(() => {
        if (effectiveJobId && isAuthenticated) {
            recordInteraction(effectiveJobId, "view");
        }
    }, [effectiveJobId, isAuthenticated]);

    const updateFilters = useCallback(
        <K extends keyof JobFilters>(key: K, value: JobFilters[K]) => {
            // Any filter change invalidates the current page.
            const next = { ...filters, [key]: value, page: key === "page" ? value : 1 };
            setSearchParams(writeFilters(next as JobFilters));
        },
        [filters, setSearchParams],
    );

    const saveMutation = useMutation({
        mutationFn: async (target: JobDetail) =>
            target.is_saved ? unsaveJob(target.id) : saveJob(target.id),
        onSuccess: async (_data, target) => {
            // Await the refetch: invalidate alone resolves before the new data
            // lands, and a save that silently leaves the button unchanged is
            // indistinguishable from a click that did nothing.
            await Promise.all([
                queryClient.invalidateQueries({ queryKey: ["job", target.id] }),
                queryClient.invalidateQueries({ queryKey: ["jobs"] }),
            ]);
            setNotice(target.is_saved ? "Removed from saved jobs." : "Job saved.");
            if (!target.is_saved) recordInteraction(target.id, "save");
        },
        onError: (error) => {
            const apiError = toApiError(error);
            setNotice(
                apiError.status === 401
                    ? "Sign in to save jobs."
                    : apiError.message || "Could not save this job.",
            );
        },
    });

    const requireAuth = (action: () => void) => {
        if (!isAuthenticated) {
            if (isConfigured) {
                login(window.location.pathname + window.location.search);
            } else {
                setNotice("Sign in is not configured yet. Set the Cognito environment variables.");
            }
            return;
        }
        action();
    };

    return (
        <section className="flex h-full flex-col gap-4 py-6">
            <SearchBar
                initial={filters.q}
                onSearch={(value) => updateFilters("q", value)}
            />

            <JobFiltersBar
                filters={filters}
                countries={countries}
                isLoadingCountries={isLoadingCountries}
                isFetching={isFetching && !isLoadingJobs}
                onChange={updateFilters}
                onReset={() => setSearchParams(new URLSearchParams())}
            />

            {results?.stale_as_of && (
                <p className="rounded-md border border-amber-200 bg-amber-50 px-4 py-2 text-sm text-amber-800">
                    The job provider is unavailable. Showing saved results from{" "}
                    {new Date(results.stale_as_of).toLocaleString()}.
                </p>
            )}

            {searchError && (
                <p className="rounded-md border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">
                    {toApiError(searchError).message}
                </p>
            )}

            {notice && (
                <div className="flex items-center justify-between rounded-md border bg-muted px-4 py-2 text-sm">
                    <span>{notice}</span>
                    <button onClick={() => setNotice(null)} className="text-xs hover:underline">
                        Dismiss
                    </button>
                </div>
            )}

            <div className="grid flex-1 grid-cols-12 gap-4 overflow-hidden">
                <JobList
                    jobs={jobs}
                    selectedJobId={effectiveJobId}
                    isLoading={isLoadingJobs}
                    page={filters.page}
                    hasMore={Boolean(results?.has_more)}
                    onSelect={setSelectedJobId}
                    onPageChange={(page) => updateFilters("page", page)}
                />

                <JobDetailPanel
                    job={job ?? null}
                    isLoading={isLoadingDetail && !job}
                    isSaving={saveMutation.isPending}
                    onSave={(target) => requireAuth(() => saveMutation.mutate(target))}
                    onPractice={(target) =>
                        requireAuth(() => {
                            recordInteraction(target.id, "practice_started");
                            navigate(`/practice/${target.id}`);
                        })
                    }
                    onApplyClick={(target) => {
                        // Strongest intent signal we collect. Never block the click.
                        if (isAuthenticated) recordInteraction(target.id, "apply_clicked");
                    }}
                />
            </div>
        </section>
    );
}

function SearchBar({
    initial,
    onSearch,
}: {
    initial: string;
    onSearch: (value: string) => void;
}) {
    const [value, setValue] = useState(initial);

    useEffect(() => setValue(initial), [initial]);

    return (
        <form
            onSubmit={(event) => {
                event.preventDefault();
                onSearch(value);
            }}
            className="flex gap-2"
        >
            <input
                type="search"
                value={value}
                onChange={(event) => setValue(event.target.value)}
                placeholder="Search job titles, skills or companies…"
                className="h-11 flex-1 rounded-full border bg-muted/40 px-5 text-sm outline-none transition focus:border-primary focus:bg-background"
            />
            <button
                type="submit"
                className="rounded-full bg-primary px-6 text-sm font-medium text-primary-foreground transition hover:opacity-90"
            >
                Search
            </button>
        </form>
    );
}
