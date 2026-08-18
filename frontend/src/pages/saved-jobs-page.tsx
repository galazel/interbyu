import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Bookmark, ExternalLink } from "lucide-react";

import { listSavedJobs } from "@/services/job-service";
import { Skeleton } from "@/components/ui/skeleton";

export default function SavedJobsPage() {
    const {
        data: jobs = [],
        isLoading,
        error,
    } = useQuery({
        queryKey: ["saved-jobs"],
        queryFn: listSavedJobs,
    });

    return (
        <div className="h-full overflow-y-auto py-8 no-scrollbar">
            <header className="mb-6">
                <h1 className="flex items-center gap-2 text-3xl font-bold">
                    <Bookmark className="h-7 w-7" />
                    Saved jobs
                </h1>
                <p className="mt-1 text-muted-foreground">
                    Jobs you bookmarked, newest first.
                </p>
            </header>

            {isLoading && (
                <div className="space-y-3">
                    <Skeleton className="h-24 w-full" />
                    <Skeleton className="h-24 w-full" />
                    <Skeleton className="h-24 w-full" />
                </div>
            )}

            {error && (
                <p className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
                    Could not load your saved jobs.
                </p>
            )}

            {!isLoading && !error && jobs.length === 0 && (
                <div className="rounded-lg border bg-card p-10 text-center">
                    <Bookmark className="mx-auto h-8 w-8 text-muted-foreground" />
                    <p className="mt-3 font-medium">Nothing saved yet</p>
                    <p className="mt-1 text-sm text-muted-foreground">
                        Save a job from the search results and it will show up here.
                    </p>
                    <Link
                        to="/"
                        className="mt-5 inline-block rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition hover:opacity-90"
                    >
                        Browse jobs
                    </Link>
                </div>
            )}

            <div className="space-y-3">
                {jobs.map((job) => (
                    <article
                        key={job.id}
                        className="flex items-start justify-between gap-4 rounded-lg border bg-card p-5"
                    >
                        <div className="min-w-0">
                            <h2 className="font-semibold">{job.title}</h2>
                            <p className="text-sm text-muted-foreground">
                                {job.company}
                                {job.location ? ` · ${job.location}` : ""}
                            </p>
                            {job.salary_text && (
                                <p className="mt-1 text-sm text-green-700 dark:text-green-400">
                                    {job.salary_text}
                                </p>
                            )}
                            {job.skills.length > 0 && (
                                <div className="mt-3 flex flex-wrap gap-1.5">
                                    {job.skills.slice(0, 6).map((skill) => (
                                        <span
                                            key={skill}
                                            className="rounded-full border px-2 py-0.5 text-xs"
                                        >
                                            {skill}
                                        </span>
                                    ))}
                                </div>
                            )}
                        </div>

                        <div className="flex shrink-0 flex-col gap-2">
                            <Link
                                to={`/practice/${job.id}`}
                                className="rounded-md bg-primary px-4 py-2 text-center text-sm font-medium text-primary-foreground transition hover:opacity-90"
                            >
                                Practice
                            </Link>
                            {job.source_url && (
                                <a
                                    href={job.source_url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="inline-flex items-center gap-1.5 rounded-md border px-4 py-2 text-sm transition hover:bg-muted"
                                >
                                    <ExternalLink className="h-3.5 w-3.5" />
                                    Apply
                                </a>
                            )}
                        </div>
                    </article>
                ))}
            </div>
        </div>
    );
}
