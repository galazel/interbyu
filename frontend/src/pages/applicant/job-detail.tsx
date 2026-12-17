import { Skeleton } from "@/components/ui/skeleton";
import { Bookmark, BookmarkCheck, Bot, ExternalLink } from "lucide-react";
import type { JobDetail } from "@/types/job";

interface JobDetailPanelProps {
    job: JobDetail | null;
    isLoading: boolean;
    isSaving: boolean;
    onSave: (job: JobDetail) => void;
    onPractice: (job: JobDetail) => void;
    onApplyClick: (job: JobDetail) => void;
}

export function JobDetailPanel({
    job,
    isLoading,
    isSaving,
    onSave,
    onPractice,
    onApplyClick,
}: JobDetailPanelProps) {
    if (isLoading) {
        return (
            <main className="col-span-8 overflow-y-auto rounded-lg border bg-card p-8 no-scrollbar">
                <div className="flex gap-6">
                    <Skeleton className="h-20 w-20 shrink-0 rounded-lg" />
                    <div className="flex-1 space-y-3">
                        <Skeleton className="h-8 w-2/3" />
                        <Skeleton className="h-5 w-1/3" />
                        <Skeleton className="h-4 w-1/4" />
                    </div>
                </div>
                <div className="mt-8 flex gap-4">
                    <Skeleton className="h-12 w-44 rounded-md" />
                    <Skeleton className="h-12 w-40 rounded-md" />
                </div>
                <div className="mt-10 space-y-4">
                    <Skeleton className="h-6 w-36" />
                    <Skeleton className="h-4 w-full" />
                    <Skeleton className="h-4 w-5/6" />
                </div>
            </main>
        );
    }

    if (!job) {
        return (
            <main className="col-span-8 flex items-center justify-center rounded-lg border bg-card text-muted-foreground">
                Select a job to view details
            </main>
        );
    }

    return (
        <main className="col-span-8 overflow-y-auto rounded-lg border bg-card p-8 no-scrollbar">
            <div className="flex gap-6">
                <img
                    src={job.company_logo_url ?? "https://placehold.co/80x80"}
                    alt=""
                    className="h-20 w-20 rounded-lg border object-contain"
                />

                <div className="flex-1">
                    <h1 className="text-3xl font-bold">{job.title}</h1>
                    <p className="mt-2 text-lg">{job.company}</p>
                    {job.location && <p className="text-muted-foreground">{job.location}</p>}

                    <div className="mt-4 flex flex-wrap gap-2">
                        {job.provider === "sample" && (
                            <span className="rounded-full border border-violet-200 bg-violet-50 px-3 py-1 text-sm font-medium text-violet-700 dark:border-violet-800 dark:bg-violet-950 dark:text-violet-200">
                                Practice job · sample listing
                            </span>
                        )}
                        {job.employment_type && (
                            <span className="rounded-full border px-3 py-1 text-sm">
                                {job.employment_type}
                            </span>
                        )}
                        {job.is_remote && (
                            <span className="rounded-full border border-blue-200 bg-blue-50 px-3 py-1 text-sm text-blue-700">
                                Remote
                            </span>
                        )}
                        {job.salary_text && (
                            <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-sm font-medium text-emerald-700">
                                {job.salary_text}
                            </span>
                        )}
                    </div>
                </div>
            </div>

            {/*
              Practice is the product, so it leads. The real employer link stays
              a clear secondary — people should still be able to actually apply.
            */}
            <div className="mt-8 flex flex-wrap gap-4">
                <button
                    onClick={() => onPractice(job)}
                    className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-3 font-medium text-primary-foreground transition hover:opacity-90"
                >
                    <Bot className="h-4 w-4" />
                    Practice Interview
                </button>

                {job.source_url && job.provider !== "sample" && (
                    <a
                        href={job.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        onClick={() => onApplyClick(job)}
                        className="inline-flex items-center gap-2 rounded-md border px-6 py-3 transition hover:bg-muted"
                    >
                        <ExternalLink className="h-4 w-4" />
                        Apply on {job.publisher ?? "employer site"}
                    </a>
                )}

                <button
                    onClick={() => onSave(job)}
                    disabled={isSaving}
                    className="inline-flex items-center gap-2 rounded-md border px-6 py-3 transition hover:bg-muted disabled:opacity-50"
                >
                    {job.is_saved ? (
                        <>
                            <BookmarkCheck className="h-4 w-4" />
                            Saved
                        </>
                    ) : (
                        <>
                            <Bookmark className="h-4 w-4" />
                            Save Job
                        </>
                    )}
                </button>
            </div>

            {job.skills.length > 0 && (
                <section className="mt-10">
                    <h2 className="mb-4 text-xl font-semibold">Skills</h2>
                    <div className="flex flex-wrap gap-2">
                        {job.skills.map((skill) => (
                            <span
                                key={skill}
                                className="rounded-full border bg-muted px-3 py-1 text-sm"
                            >
                                {skill}
                            </span>
                        ))}
                    </div>
                </section>
            )}

            {job.requirements.length > 0 && (
                <section className="mt-10">
                    <h2 className="mb-4 text-xl font-semibold">Requirements</h2>
                    <ul className="list-disc space-y-1 pl-5 leading-7 text-muted-foreground">
                        {job.requirements.map((item) => (
                            <li key={item}>{item}</li>
                        ))}
                    </ul>
                </section>
            )}

            <section className="mt-10">
                <h2 className="mb-4 text-xl font-semibold">Job Description</h2>
                <div className="whitespace-pre-line leading-7 text-muted-foreground">
                    {job.description}
                </div>
            </section>

            {job.benefits.length > 0 && (
                <section className="mt-10">
                    <h2 className="mb-4 text-xl font-semibold">Benefits</h2>
                    <div className="flex flex-wrap gap-2">
                        {job.benefits.map((benefit) => (
                            <span
                                key={benefit}
                                className="rounded-full border bg-muted px-3 py-2 text-sm"
                            >
                                {benefit}
                            </span>
                        ))}
                    </div>
                </section>
            )}
        </main>
    );
}
