import { useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, FileText, Loader2, TriangleAlert, Upload } from "lucide-react";

import { getJob } from "@/services/job-service";
import { screenResume, type ScreeningResult } from "@/services/interview-service";
import { toApiError } from "@/services/api-client";
import { useAuth } from "@/contexts/auth-context";
import { Skeleton } from "@/components/ui/skeleton";
import { Progress } from "@/pages/applicant/practice-steps";

/**
 * Step 1 of the practice flow, and nothing else.
 *
 * Screening decides whether there is an interview at all, so it gets its own
 * page and its own outcome page. Stacking the upload, the verdict and the
 * interview on one screen made a rejection look like a section the candidate
 * had merely failed to scroll past.
 */
export default function PracticePage() {
    const { jobId = "" } = useParams();
    const navigate = useNavigate();
    const queryClient = useQueryClient();
    const { user } = useAuth();

    const [error, setError] = useState<string | null>(null);
    const fileInput = useRef<HTMLInputElement>(null);

    const { data: job, isLoading: loadingJob } = useQuery({
        queryKey: ["job", jobId],
        queryFn: () => getJob(jobId),
        enabled: Boolean(jobId),
    });

    const screenMutation = useMutation({
        mutationFn: (file: File) =>
            screenResume(file, jobId, {
                name: user?.name ?? "Candidate",
                email: user?.email ?? "candidate@example.com",
            }),
        onSuccess: (result: ScreeningResult) => {
            setError(null);
            // The next page reads the verdict from here rather than from
            // router state, so a reload on either page still has it.
            queryClient.setQueryData(["screening", jobId], result);
            navigate(
                result.qualified
                    ? `/practice/${jobId}/interview`
                    : `/practice/${jobId}/result`,
            );
        },
        onError: (err) => setError(toApiError(err).message),
    });

    if (loadingJob) {
        return (
            <div className="space-y-4 py-8">
                <Skeleton className="h-10 w-1/3" />
                <Skeleton className="h-64 w-full" />
            </div>
        );
    }

    if (!job) {
        return (
            <div className="py-16 text-center text-muted-foreground">
                <p>That job could not be found.</p>
                <Link to="/" className="mt-4 inline-block text-primary hover:underline">
                    Back to jobs
                </Link>
            </div>
        );
    }

    return (
        <div className="h-full overflow-y-auto py-8 no-scrollbar">
            <Link
                to="/"
                className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
            >
                <ArrowLeft className="h-4 w-4" />
                Back to jobs
            </Link>

            <header className="mt-4">
                <h1 className="text-3xl font-bold">{job.title}</h1>
                <p className="text-lg text-muted-foreground">
                    {job.company}
                    {job.location ? ` · ${job.location}` : ""}
                </p>
            </header>

            <Progress current={0} blocked={false} />

            {error && (
                <div className="mt-6 flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-4 text-sm">
                    <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{error}</span>
                </div>
            )}

            {/* The upload is the only action on this page, so it sits centred
                rather than hugging the left edge of a very wide layout. */}
            <section className="mx-auto mt-8 max-w-xl rounded-lg border bg-card p-8 text-center">
                <FileText className="mx-auto h-8 w-8 text-muted-foreground" />

                <h2 className="mt-4 text-xl font-semibold">Screen your resume</h2>
                <p className="mx-auto mt-2 max-w-md text-sm text-muted-foreground">
                    Required. The interview questions are built from your actual
                    experience, so the interview cannot start without it.
                </p>

                <input
                    ref={fileInput}
                    type="file"
                    accept=".pdf,.docx,.doc"
                    className="hidden"
                    onChange={(event) => {
                        const file = event.target.files?.[0];
                        if (file) screenMutation.mutate(file);
                        event.target.value = "";
                    }}
                />

                <button
                    onClick={() => fileInput.current?.click()}
                    disabled={screenMutation.isPending}
                    className="mt-6 inline-flex items-center gap-2 rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition hover:opacity-90 disabled:opacity-50"
                >
                    {screenMutation.isPending ? (
                        <>
                            <Loader2 className="h-4 w-4 animate-spin" />
                            Screening…
                        </>
                    ) : (
                        <>
                            <Upload className="h-4 w-4" />
                            Upload resume (PDF or DOCX)
                        </>
                    )}
                </button>

                <p className="mt-4 text-xs text-muted-foreground">
                    We read it once to score your fit. Nothing is shared with the employer.
                </p>
            </section>
        </div>
    );
}
