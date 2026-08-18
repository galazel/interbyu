import { useState } from "react";
import { Link, Navigate, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Loader2, Play, TriangleAlert } from "lucide-react";

import { getJob } from "@/services/job-service";
import {
    listInterviews,
    startInterview,
    type ScreeningResult,
} from "@/services/interview-service";
import { toApiError } from "@/services/api-client";
import type { Difficulty } from "@/types/interview";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/pages/applicant/practice-steps";

const DIFFICULTIES: { value: Difficulty; label: string; hint: string }[] = [
    { value: "easy", label: "Easy", hint: "Fundamentals and your own experience" },
    { value: "standard", label: "Standard", hint: "Pitched at the posting" },
    { value: "hard", label: "Hard", hint: "Trade-offs and failure modes" },
];

/**
 * Step 2. Reachable only with a passing screening in hand — the questions are
 * generated from it, so there is nothing to ask without one.
 */
export default function InterviewSetupPage() {
    const { jobId = "" } = useParams();
    const navigate = useNavigate();
    const queryClient = useQueryClient();

    const [difficulty, setDifficulty] = useState<Difficulty>("standard");
    const [error, setError] = useState<string | null>(null);

    const screening = queryClient.getQueryData<ScreeningResult>(["screening", jobId]);

    const { data: job, isLoading: loadingJob } = useQuery({
        queryKey: ["job", jobId],
        queryFn: () => getJob(jobId),
        enabled: Boolean(jobId),
    });

    const { data: attempts = [] } = useQuery({
        queryKey: ["interviews", jobId],
        queryFn: () => listInterviews(jobId),
        enabled: Boolean(jobId),
    });

    const startMutation = useMutation({
        mutationFn: () => startInterview(jobId, { difficulty }),
        onSuccess: (turn) => navigate(`/interview/${turn.session_id}`),
        onError: (err) => setError(toApiError(err).message),
    });

    // Guard the step rather than disabling a button on it: arriving here
    // without a verdict means the flow was skipped, not that a control is off.
    if (!screening) {
        return <Navigate to={`/practice/${jobId}`} replace />;
    }
    if (!screening.qualified) {
        return <Navigate to={`/practice/${jobId}/result`} replace />;
    }

    if (loadingJob) {
        return (
            <div className="space-y-4 py-8">
                <Skeleton className="h-10 w-1/3" />
                <Skeleton className="h-64 w-full" />
            </div>
        );
    }

    return (
        <div className="h-full overflow-y-auto py-8 no-scrollbar">
            <Link
                to={`/practice/${jobId}/result`}
                className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
            >
                <ArrowLeft className="h-4 w-4" />
                Back to your screening result
            </Link>

            <header className="mt-4">
                <h1 className="text-3xl font-bold">{job?.title ?? "Take the interview"}</h1>
                {job && (
                    <p className="text-lg text-muted-foreground">
                        {job.company}
                        {job.location ? ` · ${job.location}` : ""}
                    </p>
                )}
            </header>

            <Progress current={1} blocked={false} />

            <div className="mt-8 flex items-center gap-2 rounded-md border border-green-200 bg-green-50 p-4 text-sm text-green-900 dark:border-green-900 dark:bg-green-950 dark:text-green-200">
                <CheckCircle2 className="h-5 w-5 shrink-0" />
                <span>
                    You passed screening with {Math.round(screening.analysis.overall_match_score)}
                    /100.{" "}
                    <Link
                        to={`/practice/${jobId}/result`}
                        className="underline underline-offset-4"
                    >
                        See the full breakdown
                    </Link>
                </span>
            </div>

            {error && (
                <div className="mt-6 flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
                    <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{error}</span>
                </div>
            )}

            <section className="mt-6 rounded-lg border bg-card p-6">
                <h2 className="flex items-center gap-2 text-xl font-semibold">
                    <Play className="h-5 w-5" />
                    Take the interview
                </h2>
                <p className="mt-1 text-sm text-muted-foreground">
                    It runs as a call: the interviewer speaks, your microphone opens, and
                    a pause ends each answer. You will be scored per question.
                </p>

                <div className="mt-5 flex flex-wrap gap-2">
                    {DIFFICULTIES.map((option) => (
                        <button
                            key={option.value}
                            onClick={() => setDifficulty(option.value)}
                            className={`rounded-md border px-4 py-2 text-left text-sm transition ${
                                difficulty === option.value
                                    ? "border-primary bg-primary/10"
                                    : "hover:bg-accent"
                            }`}
                        >
                            <span className="block font-medium">{option.label}</span>
                            <span className="block text-xs text-muted-foreground">
                                {option.hint}
                            </span>
                        </button>
                    ))}
                </div>

                <button
                    onClick={() => startMutation.mutate()}
                    disabled={startMutation.isPending}
                    className="mt-6 inline-flex items-center gap-2 rounded-md bg-primary px-6 py-3 font-medium text-primary-foreground transition hover:opacity-90 disabled:opacity-50"
                >
                    {startMutation.isPending ? (
                        <>
                            <Loader2 className="h-4 w-4 animate-spin" />
                            Preparing your questions…
                        </>
                    ) : (
                        <>
                            <Play className="h-4 w-4" />
                            {attempts.length > 0 ? "Start another attempt" : "Start interview"}
                        </>
                    )}
                </button>
            </section>

            {attempts.length > 0 && (
                <section className="mt-6 rounded-lg border bg-card p-6">
                    <h2 className="text-xl font-semibold">Your attempts</h2>
                    <ul className="mt-4 divide-y">
                        {attempts.map((attempt) => (
                            <li
                                key={attempt.session_id}
                                className="flex items-center justify-between py-3"
                            >
                                <div>
                                    <p className="font-medium">Attempt {attempt.attempt_number}</p>
                                    <p className="text-xs text-muted-foreground">
                                        {attempt.answered_count}/{attempt.total_questions} answered
                                        {" · "}
                                        {attempt.status.replace("_", " ")}
                                    </p>
                                </div>

                                <div className="flex items-center gap-4">
                                    {attempt.overall_score !== null && (
                                        <span className="text-lg font-semibold">
                                            {Math.round(attempt.overall_score)}
                                            <span className="text-sm text-muted-foreground">
                                                /100
                                            </span>
                                        </span>
                                    )}
                                    <Link
                                        to={
                                            attempt.status === "completed"
                                                ? `/interview/${attempt.session_id}/result`
                                                : `/interview/${attempt.session_id}`
                                        }
                                        className="text-sm text-primary hover:underline"
                                    >
                                        {attempt.status === "completed" ? "View result" : "Resume"}
                                    </Link>
                                </div>
                            </li>
                        ))}
                    </ul>
                </section>
            )}
        </div>
    );
}
