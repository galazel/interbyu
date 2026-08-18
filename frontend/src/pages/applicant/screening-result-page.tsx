import { Link, Navigate, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Play, TriangleAlert, Upload } from "lucide-react";

import { getJob } from "@/services/job-service";
import type { ScreeningResult } from "@/services/interview-service";
import { Progress } from "@/pages/applicant/practice-steps";

/**
 * The screening verdict, on its own page.
 *
 * A rejection is the end of this journey, and it deserves more than a red box
 * under an upload button: what was missing, how to close it, and what to do
 * next. A pass lands here too when the candidate navigates back to it.
 */
export default function ScreeningResultPage() {
    const { jobId = "" } = useParams();
    const queryClient = useQueryClient();

    const result = queryClient.getQueryData<ScreeningResult>(["screening", jobId]);

    const { data: job } = useQuery({
        queryKey: ["job", jobId],
        queryFn: () => getJob(jobId),
        enabled: Boolean(jobId),
    });

    // Nothing to show without a verdict — send them back to screen first.
    if (!result) {
        return <Navigate to={`/practice/${jobId}`} replace />;
    }

    const { analysis, coaching, qualified } = result;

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
                <h1 className="text-3xl font-bold">{job?.title ?? "Screening result"}</h1>
                {job && (
                    <p className="text-lg text-muted-foreground">
                        {job.company}
                        {job.location ? ` · ${job.location}` : ""}
                    </p>
                )}
            </header>

            <Progress current={qualified ? 1 : 0} blocked={!qualified} />

            <section className="mt-8 rounded-lg border bg-card p-6">
                <div className="flex items-center gap-3">
                    {qualified ? (
                        <CheckCircle2 className="h-7 w-7 text-green-600" />
                    ) : (
                        <TriangleAlert className="h-7 w-7 text-amber-500" />
                    )}
                    <div>
                        <p className="text-xl font-semibold">{analysis.status}</p>
                        <p className="text-sm text-muted-foreground">
                            Match score {Math.round(analysis.overall_match_score)}/100
                        </p>
                    </div>
                </div>

                <p className="mt-5 text-sm">{analysis.feedback}</p>

                <div className="mt-6 grid gap-6 md:grid-cols-2">
                    {analysis.matched_skills.length > 0 && (
                        <SkillList
                            title="Matched skills"
                            items={analysis.matched_skills}
                            tone="good"
                        />
                    )}
                    {analysis.missing_required_skills.length > 0 && (
                        <SkillList
                            title="Missing required skills"
                            items={analysis.missing_required_skills}
                            tone="bad"
                        />
                    )}
                </div>

                {analysis.strengths.length > 0 && (
                    <Bullets title="Strengths" items={analysis.strengths} />
                )}
                {analysis.weaknesses.length > 0 && (
                    <Bullets title="Weaknesses" items={analysis.weaknesses} />
                )}
                {analysis.missing_requirements.length > 0 && (
                    <Bullets
                        title="Requirements you did not meet"
                        items={analysis.missing_requirements}
                    />
                )}
            </section>

            {coaching && (
                <section className="mt-6 rounded-lg border bg-card p-6">
                    <h2 className="text-xl font-semibold">How to close the gap</h2>
                    <p className="mt-1 text-sm text-muted-foreground">{coaching.summary}</p>

                    {coaching.skill_gaps.length > 0 && (
                        <div className="mt-5">
                            <h3 className="font-semibold">Skill gaps</h3>
                            <ul className="mt-3 space-y-3">
                                {coaching.skill_gaps.map((gap) => (
                                    <li key={gap.skill} className="text-sm">
                                        <span className="font-medium">{gap.skill}</span>
                                        <span className="ml-2 rounded-full border px-2 py-0.5 text-xs text-muted-foreground">
                                            {gap.severity.replace("_", " ")}
                                        </span>
                                        <p className="mt-1 text-muted-foreground">
                                            {gap.how_to_close}
                                        </p>
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}

                    {coaching.resume_improvements.length > 0 && (
                        <div className="mt-6">
                            <h3 className="font-semibold">Fix your resume</h3>
                            <ul className="mt-3 space-y-3">
                                {coaching.resume_improvements.map((item) => (
                                    <li key={`${item.section}-${item.issue}`} className="text-sm">
                                        <span className="font-medium">{item.section}</span>
                                        <p className="text-muted-foreground">{item.issue}</p>
                                        <p className="mt-0.5">{item.suggestion}</p>
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}

                    {coaching.learning_path.length > 0 && (
                        <div className="mt-6">
                            <h3 className="font-semibold">Learning path</h3>
                            <ol className="mt-3 space-y-2">
                                {coaching.learning_path.map((step) => (
                                    <li key={step.step} className="flex gap-3 text-sm">
                                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground">
                                            {step.step}
                                        </span>
                                        <span>
                                            {step.goal}
                                            <span className="ml-2 text-xs text-muted-foreground">
                                                ~{step.estimated_weeks} weeks
                                            </span>
                                        </span>
                                    </li>
                                ))}
                            </ol>
                        </div>
                    )}

                    <p className="mt-6 text-sm italic text-muted-foreground">
                        {coaching.encouragement}
                    </p>
                </section>
            )}

            <section className="mt-6 rounded-lg border border-dashed bg-card p-6">
                <h2 className="text-xl font-semibold">
                    {qualified ? "You are through to the interview" : "Where to go from here"}
                </h2>
                <p className="mt-1 text-sm text-muted-foreground">
                    {qualified
                        ? "Your resume passed screening for this role."
                        : "This role is out of reach for now, so the interview stays closed. Work through the gaps above, or find a role that matches your experience today."}
                </p>

                <div className="mt-5 flex flex-wrap gap-3">
                    {qualified ? (
                        <Link
                            to={`/practice/${jobId}/interview`}
                            className="inline-flex items-center gap-2 rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition hover:opacity-90"
                        >
                            <Play className="h-4 w-4" />
                            Continue to the interview
                        </Link>
                    ) : (
                        <Link
                            to="/"
                            className="inline-flex items-center gap-2 rounded-md bg-primary px-5 py-2.5 text-sm font-medium text-primary-foreground transition hover:opacity-90"
                        >
                            <ArrowLeft className="h-4 w-4" />
                            Find a role you match
                        </Link>
                    )}

                    <Link
                        to={`/practice/${jobId}`}
                        className="inline-flex items-center gap-2 rounded-md border px-5 py-2.5 text-sm font-medium transition hover:bg-accent"
                    >
                        <Upload className="h-4 w-4" />
                        Try a different resume
                    </Link>
                </div>
            </section>
        </div>
    );
}

function Bullets({ title, items }: { title: string; items: string[] }) {
    return (
        <div className="mt-6">
            <h3 className="font-semibold">{title}</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-muted-foreground">
                {items.map((item) => (
                    <li key={item}>{item}</li>
                ))}
            </ul>
        </div>
    );
}

function SkillList({
    title,
    items,
    tone,
}: {
    title: string;
    items: string[];
    tone: "good" | "bad";
}) {
    return (
        <div>
            <h3 className="text-sm font-semibold">{title}</h3>
            <div className="mt-2 flex flex-wrap gap-2">
                {items.map((item) => (
                    <span
                        key={item}
                        className={`rounded-full px-3 py-1 text-xs ${
                            tone === "good"
                                ? "bg-green-100 text-green-800 dark:bg-green-950 dark:text-green-300"
                                : "bg-amber-100 text-amber-900 dark:bg-amber-950 dark:text-amber-300"
                        }`}
                    >
                        {item}
                    </span>
                ))}
            </div>
        </div>
    );
}
