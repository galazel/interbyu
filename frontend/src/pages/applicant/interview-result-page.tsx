import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, TrendingUp } from "lucide-react";
import { getResult } from "@/services/interview-service";
import type { InterviewResult, TurnFeedback } from "@/types/interview";
import { Skeleton } from "@/components/ui/skeleton";

export default function InterviewResultPage() {
    const { sessionId = "" } = useParams();

    const { data: result, isLoading } = useQuery({
        queryKey: ["interview-result", sessionId],
        queryFn: () => getResult(sessionId),
        enabled: Boolean(sessionId),
    });

    if (isLoading) {
        return (
            <div className="space-y-4 py-10">
                <Skeleton className="h-32 w-full" />
                <Skeleton className="h-64 w-full" />
            </div>
        );
    }

    if (!result) {
        return (
            <div className="py-16 text-center text-muted-foreground">
                <p>That result could not be found.</p>
                <Link to="/" className="mt-4 inline-block text-primary hover:underline">
                    Back to jobs
                </Link>
            </div>
        );
    }

    if (result.status === "abandoned") {
        return (
            <div className="mx-auto max-w-2xl py-16 text-center">
                <h1 className="text-2xl font-semibold">This attempt was not scored</h1>
                <p className="mt-3 text-muted-foreground">
                    No questions were answered, so there is nothing to score. The attempt
                    has not been counted against you.
                </p>
                <Link
                    to="/"
                    className="mt-6 inline-block rounded-md bg-primary px-6 py-3 font-medium text-primary-foreground"
                >
                    Find a job to practise
                </Link>
            </div>
        );
    }

    return (
        <div className="h-full overflow-y-auto py-8 no-scrollbar">
            <div className="mx-auto max-w-3xl">
                <Link
                    to="/"
                    className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
                >
                    <ArrowLeft className="h-4 w-4" />
                    Back to jobs
                </Link>

                <Headline result={result} />
                <Breakdown result={result} />

                {result.recommendation && (
                    <section className="mt-6 rounded-lg border bg-card p-6">
                        <h2 className="flex items-center gap-2 text-xl font-semibold">
                            <TrendingUp className="h-5 w-5" />
                            What to fix first
                        </h2>
                        <p className="mt-3 text-sm leading-relaxed">{result.recommendation}</p>

                        {result.learning_path.length > 0 && (
                            <ol className="mt-5 space-y-4">
                                {result.learning_path.map((step) => (
                                    <li key={step.step} className="flex gap-4">
                                        <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-foreground">
                                            {step.step}
                                        </span>
                                        <div>
                                            <p className="font-medium">{step.goal}</p>
                                            <p className="text-sm text-muted-foreground">
                                                {step.why}
                                            </p>
                                            <p className="mt-1 text-xs text-muted-foreground">
                                                About {step.estimated_weeks}{" "}
                                                {step.estimated_weeks === 1 ? "week" : "weeks"}
                                            </p>
                                        </div>
                                    </li>
                                ))}
                            </ol>
                        )}
                    </section>
                )}

                <StrengthsAndWeaknesses result={result} />

                <section className="mt-6">
                    <h2 className="text-xl font-semibold">Question by question</h2>
                    <div className="mt-4 space-y-4">
                        {result.turns.map((turn) => (
                            <TurnDetail key={turn.turn_index} feedback={turn} />
                        ))}
                    </div>
                </section>
            </div>
        </div>
    );
}

function Headline({ result }: { result: InterviewResult }) {
    const buckets = [
        { label: "Technical", value: result.technical_score },
        { label: "Communication", value: result.communication_score },
        { label: "Confidence", value: result.confidence_score },
        { label: "Problem solving", value: result.problem_solving_score },
    ];

    return (
        <section className="mt-4 rounded-lg border bg-card p-8">
            <p className="text-sm text-muted-foreground">Attempt {result.attempt_number}</p>
            <div className="mt-2 flex items-end gap-3">
                <span className="text-6xl font-bold">{Math.round(result.overall_score)}</span>
                <span className="pb-2 text-xl text-muted-foreground">/ 100</span>
            </div>
            <p className="mt-2 text-sm text-muted-foreground">
                Scored across {result.answered_count} of {result.total_questions} questions
            </p>

            <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
                {buckets.map((bucket) => (
                    <div key={bucket.label}>
                        <div className="flex items-baseline justify-between">
                            <span className="text-sm">{bucket.label}</span>
                            <span className="text-sm font-semibold">
                                {/* Null means the rubric measured nothing here — not a zero. */}
                                {bucket.value === null ? "—" : `${Math.round(bucket.value)}%`}
                            </span>
                        </div>
                        <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-muted">
                            <div
                                className="h-full bg-primary"
                                style={{ width: `${bucket.value ?? 0}%` }}
                            />
                        </div>
                    </div>
                ))}
            </div>
        </section>
    );
}

function Breakdown({ result }: { result: InterviewResult }) {
    if (result.criterion_scores.length === 0) return null;

    return (
        <section className="mt-6 rounded-lg border bg-card p-6">
            <h2 className="text-xl font-semibold">Against the rubric</h2>
            <p className="mt-1 text-sm text-muted-foreground">
                Weakest first — this is where the marks went.
            </p>

            <ul className="mt-4 space-y-3">
                {result.criterion_scores.map((row) => (
                    <li key={row.criterion}>
                        <div className="flex items-baseline justify-between text-sm">
                            <span>{row.criterion}</span>
                            <span className="font-medium">{Math.round(row.percent)}%</span>
                        </div>
                        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-muted">
                            <div
                                className={`h-full ${
                                    row.percent >= 60 ? "bg-green-600" : "bg-amber-500"
                                }`}
                                style={{ width: `${row.percent}%` }}
                            />
                        </div>
                    </li>
                ))}
            </ul>
        </section>
    );
}

function StrengthsAndWeaknesses({ result }: { result: InterviewResult }) {
    if (result.strengths.length === 0 && result.weaknesses.length === 0) return null;

    return (
        <section className="mt-6 grid gap-4 md:grid-cols-2">
            {result.strengths.length > 0 && (
                <div className="rounded-lg border bg-card p-6">
                    <h2 className="font-semibold">What you did well</h2>
                    <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-muted-foreground">
                        {result.strengths.map((item) => (
                            <li key={item}>{item}</li>
                        ))}
                    </ul>
                </div>
            )}

            {result.weaknesses.length > 0 && (
                <div className="rounded-lg border bg-card p-6">
                    <h2 className="font-semibold">What cost you marks</h2>
                    <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-muted-foreground">
                        {result.weaknesses.map((item) => (
                            <li key={item}>{item}</li>
                        ))}
                    </ul>
                </div>
            )}
        </section>
    );
}

function TurnDetail({ feedback }: { feedback: TurnFeedback }) {
    const { evaluation } = feedback;

    return (
        <article className="rounded-lg border bg-card p-5">
            <div className="flex items-start justify-between gap-4">
                <p className="font-medium">{evaluation.question}</p>
                <span className="shrink-0 text-lg font-semibold">
                    {evaluation.scored ? Math.round(evaluation.total_score) : "—"}
                </span>
            </div>

            <p className="mt-3 whitespace-pre-wrap rounded-md bg-accent p-3 text-sm">
                {evaluation.applicant_answer || "(no answer)"}
            </p>

            <p className="mt-3 text-sm text-muted-foreground">{evaluation.overall_feedback}</p>

            {evaluation.suggestions.length > 0 && (
                <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
                    {evaluation.suggestions.map((item) => (
                        <li key={item}>{item}</li>
                    ))}
                </ul>
            )}
        </article>
    );
}
