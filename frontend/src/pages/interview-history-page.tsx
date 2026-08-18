import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { History } from "lucide-react";

import { listInterviews } from "@/services/interview-service";
import { Skeleton } from "@/components/ui/skeleton";

/** A finished attempt has a result to read; an unfinished one can be resumed. */
function destinationFor(status: string, sessionId: string): string {
    return status === "completed"
        ? `/interview/${sessionId}/result`
        : `/interview/${sessionId}`;
}

export default function InterviewHistoryPage() {
    const {
        data: sessions = [],
        isLoading,
        error,
    } = useQuery({
        queryKey: ["interviews", "all"],
        queryFn: () => listInterviews(),
    });

    return (
        <div className="h-full overflow-y-auto py-8 no-scrollbar">
            <header className="mb-6">
                <h1 className="flex items-center gap-2 text-3xl font-bold">
                    <History className="h-7 w-7" />
                    Interview history
                </h1>
                <p className="mt-1 text-muted-foreground">
                    Every attempt you have taken, newest first.
                </p>
            </header>

            {isLoading && (
                <div className="space-y-3">
                    <Skeleton className="h-20 w-full" />
                    <Skeleton className="h-20 w-full" />
                </div>
            )}

            {error && (
                <p className="rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
                    Could not load your interview history.
                </p>
            )}

            {!isLoading && !error && sessions.length === 0 && (
                <div className="rounded-lg border bg-card p-10 text-center">
                    <History className="mx-auto h-8 w-8 text-muted-foreground" />
                    <p className="mt-3 font-medium">No interviews yet</p>
                    <p className="mt-1 text-sm text-muted-foreground">
                        Pick a job and run a practice interview to see it here.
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
                {sessions.map((item) => (
                    <Link
                        key={item.session_id}
                        to={destinationFor(item.status, item.session_id)}
                        className="flex items-center justify-between gap-4 rounded-lg border bg-card p-5 transition hover:bg-accent"
                    >
                        <div className="min-w-0">
                            <h2 className="font-semibold">{item.job_title}</h2>
                            <p className="text-sm text-muted-foreground">
                                {item.company} · Attempt {item.attempt_number}
                            </p>
                            <p className="mt-1 text-xs text-muted-foreground">
                                {new Date(item.created_at).toLocaleString()} ·{" "}
                                {item.answered_count}/{item.total_questions} answered
                            </p>
                        </div>

                        <div className="shrink-0 text-right">
                            {item.overall_score !== null ? (
                                <span className="text-2xl font-bold">
                                    {Math.round(item.overall_score)}
                                    <span className="text-sm font-normal text-muted-foreground">
                                        /100
                                    </span>
                                </span>
                            ) : (
                                <span className="rounded-full border px-3 py-1 text-xs uppercase text-muted-foreground">
                                    {item.status}
                                </span>
                            )}
                        </div>
                    </Link>
                ))}
            </div>
        </div>
    );
}
