import { Check, Lock } from "lucide-react";

/**
 * The three stages of a practice run, shared by every page in the flow so the
 * tracker reads the same wherever the candidate is standing.
 */
export const STEPS = [
    { title: "Screen your resume", hint: "We check your fit for this role" },
    { title: "Take the interview", hint: "Questions built from your resume" },
    { title: "Review your result", hint: "Scores and feedback per question" },
] as const;

/**
 * Horizontal step tracker: circles joined by connectors, labels beneath.
 *
 * A blocked journey reads as stopped rather than merely pending — the
 * remaining steps go muted and locked, because the candidate is not waiting
 * for them, they are not coming.
 */
export function Progress({ current, blocked }: { current: number; blocked: boolean }) {
    return (
        <ol className="mt-8 flex items-start">
            {STEPS.map((step, index) => {
                const done = index < current;
                const active = index === current && !blocked;
                const stopped = blocked && index >= current;

                return (
                    <li
                        key={step.title}
                        className="relative flex flex-1 flex-col items-center text-center"
                    >
                        {/* Connector runs from the previous circle's centre to
                            this one's, behind both. */}
                        {index > 0 && (
                            <span
                                aria-hidden
                                className={`absolute top-5 -left-1/2 h-0.5 w-full ${
                                    // bg-muted is near-white here and vanishes
                                    // against the page; bg-border actually reads.
                                    done || active ? "bg-primary" : "bg-border"
                                }`}
                            />
                        )}

                        <span
                            className={`relative z-10 flex h-10 w-10 items-center justify-center rounded-full text-sm font-semibold transition ${
                                done
                                    ? "bg-primary text-primary-foreground"
                                    : active
                                      ? "border-2 border-primary bg-background text-primary"
                                      : stopped
                                        ? "bg-muted text-muted-foreground"
                                        : "bg-primary/90 text-primary-foreground"
                            }`}
                        >
                            {done ? (
                                <Check className="h-5 w-5" />
                            ) : stopped ? (
                                <Lock className="h-4 w-4" />
                            ) : (
                                index + 1
                            )}
                        </span>

                        <span
                            className={`mt-3 px-2 text-sm font-medium ${
                                stopped ? "text-muted-foreground" : "text-foreground"
                            }`}
                        >
                            {step.title}
                        </span>
                        <span className="mt-0.5 px-2 text-xs text-muted-foreground">
                            {stopped && index > 0 ? "Not available for this role" : step.hint}
                        </span>
                    </li>
                );
            })}
        </ol>
    );
}
