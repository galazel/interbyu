import { Skeleton } from "@/components/ui/skeleton";
import { Banknote, Building2, Clock3, MapPin } from "lucide-react";
import type { JobSummary } from "@/types/job";

interface JobListProps {
    jobs: JobSummary[];
    selectedJobId: string | null;
    isLoading: boolean;
    page: number;
    hasMore: boolean;
    onSelect: (jobId: string) => void;
    onPageChange: (page: number) => void;
}

export function JobList({
    jobs,
    selectedJobId,
    isLoading,
    page,
    hasMore,
    onSelect,
    onPageChange,
}: JobListProps) {
    if (isLoading) {
        return (
            <aside className="col-span-4 space-y-4 overflow-y-auto rounded-lg border bg-card p-4 no-scrollbar">
                {Array.from({ length: 5 }).map((_, index) => (
                    <div key={index} className="flex gap-4 rounded-lg border p-4">
                        <Skeleton className="h-14 w-14 shrink-0 rounded-md" />
                        <div className="flex-1 space-y-2">
                            <Skeleton className="h-4 w-3/4" />
                            <Skeleton className="h-3 w-1/2" />
                            <Skeleton className="h-3 w-2/3" />
                        </div>
                    </div>
                ))}
            </aside>
        );
    }

    return (
        <aside className="col-span-4 flex flex-col overflow-hidden rounded-lg border bg-card">
            <div className="flex-1 overflow-y-auto no-scrollbar">
                {jobs.length === 0 ? (
                    <div className="p-8 text-center text-sm text-muted-foreground">
                        No jobs found. Try a different search or clear your filters.
                    </div>
                ) : (
                    jobs.map((job) => (
                        <button
                            key={job.id}
                            onClick={() => onSelect(job.id)}
                            aria-current={selectedJobId === job.id}
                            className={`w-full border-b p-5 text-left transition hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring ${
                                selectedJobId === job.id ? "bg-muted" : ""
                            }`}
                        >
                            <div className="flex gap-4">
                                <img
                                    src={job.company_logo_url ?? "https://placehold.co/60x60"}
                                    alt=""
                                    className="h-14 w-14 rounded-md border object-contain"
                                />

                                <div className="min-w-0 flex-1">
                                    <h3 className="line-clamp-2 font-semibold">{job.title}</h3>

                                    <p className="mt-1 flex items-center gap-2 text-sm text-muted-foreground">
                                        <Building2 className="h-4 w-4 shrink-0" />
                                        {job.company}
                                    </p>

                                    {job.location && (
                                        <p className="mt-1 flex items-center gap-2 text-sm text-muted-foreground">
                                            <MapPin className="h-4 w-4 shrink-0" />
                                            {job.location}
                                        </p>
                                    )}

                                    {job.salary_text && (
                                        <p className="mt-1 flex items-center gap-2 text-sm font-medium text-emerald-600">
                                            <Banknote className="h-4 w-4 shrink-0" />
                                            {job.salary_text}
                                        </p>
                                    )}

                                    {job.posted_at && (
                                        <p className="mt-2 flex items-center gap-2 text-xs text-muted-foreground">
                                            <Clock3 className="h-3 w-3 shrink-0" />
                                            {formatPosted(job.posted_at)}
                                        </p>
                                    )}
                                </div>
                            </div>
                        </button>
                    ))
                )}
            </div>

            {(page > 1 || hasMore) && (
                <div className="flex items-center justify-between border-t bg-card px-4 py-3 text-sm">
                    <button
                        onClick={() => onPageChange(page - 1)}
                        disabled={page <= 1}
                        className="rounded-md border px-3 py-1.5 transition enabled:hover:bg-muted disabled:opacity-40"
                    >
                        Previous
                    </button>

                    <span className="text-muted-foreground">Page {page}</span>

                    <button
                        onClick={() => onPageChange(page + 1)}
                        disabled={!hasMore}
                        className="rounded-md border px-3 py-1.5 transition enabled:hover:bg-muted disabled:opacity-40"
                    >
                        Next
                    </button>
                </div>
            )}
        </aside>
    );
}

function formatPosted(iso: string): string {
    const posted = new Date(iso);
    const days = Math.floor((Date.now() - posted.getTime()) / 86_400_000);

    if (days <= 0) return "Posted today";
    if (days === 1) return "Posted yesterday";
    if (days < 30) return `Posted ${days} days ago`;
    return `Posted ${posted.toLocaleDateString()}`;
}
