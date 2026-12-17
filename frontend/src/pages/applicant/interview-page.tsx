import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
    Loader2,
    Mic,
    MicOff,
    PhoneOff,
    TriangleAlert,
    Video,
    VideoOff,
} from "lucide-react";
import {
    finishInterview,
    getInterview,
    submitAudioAnswer,
} from "@/services/interview-service";
import { toApiError } from "@/services/api-client";
import type { InterviewTurn } from "@/types/interview";
import { Skeleton } from "@/components/ui/skeleton";

/**
 * The interview runs as a call, not a form.
 *
 * The interviewer speaks the question, the mic opens on its own, and a pause
 * ends the turn — the candidate never presses anything to answer. That is the
 * point: a real interview does not let you draft, reread and edit, so neither
 * does this. There is deliberately no text box.
 */

/** Turn ends after this much silence, once the candidate has actually spoken. */
const SILENCE_MS = 2500;

/** A turn cannot run forever, in case the room itself is noisy. */
const MAX_TURN_MS = 120_000;

/** Below this RMS the microphone is considered quiet. */
const SILENCE_THRESHOLD = 0.015;

type CallPhase =
    | "connecting"
    | "asking"
    | "listening"
    | "submitting"
    | "finished"
    | "blocked";

export default function InterviewPage() {
    const { sessionId = "" } = useParams();
    const navigate = useNavigate();

    const [turn, setTurn] = useState<InterviewTurn | null>(null);
    const [phase, setPhase] = useState<CallPhase>("connecting");
    const [error, setError] = useState<string | null>(null);
    const [lastScore, setLastScore] = useState<number | null>(null);
    const [isMuted, setIsMuted] = useState(false);
    const [isCameraOff, setIsCameraOff] = useState(false);
    const [level, setLevel] = useState(0);
    const [submittingSeconds, setSubmittingSeconds] = useState(0);

    useEffect(() => {
        if (phase !== "submitting") return;
        setSubmittingSeconds(0);
        const timer = window.setInterval(() => setSubmittingSeconds((seconds) => seconds + 1), 1000);
        return () => window.clearInterval(timer);
    }, [phase]);

    const videoRef = useRef<HTMLVideoElement | null>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const recorderRef = useRef<MediaRecorder | null>(null);
    const chunksRef = useRef<Blob[]>([]);
    const audioContextRef = useRef<AudioContext | null>(null);
    const monitorRef = useRef<number | null>(null);

    const { data, isLoading } = useQuery({
        queryKey: ["interview", sessionId],
        queryFn: () => getInterview(sessionId),
        enabled: Boolean(sessionId),
    });

    useEffect(() => {
        if (data && !turn) setTurn(data);
    }, [data, turn]);

    const audioMutation = useMutation({
        mutationFn: (recording: Blob) => submitAudioAnswer(sessionId, recording),
        onSuccess: (next) => {
            if (next.feedback) setLastScore(next.feedback.evaluation.total_score);
            setTurn(next);
            setError(null);
            setPhase(next.question === null ? "finished" : "asking");
        },
        onError: (err) => {
            setError(toApiError(err).message);
            // A failed upload must not strand the call: ask again so the
            // candidate can retry the same question by speaking.
            setPhase("asking");
        },
    });

    const finishMutation = useMutation({
        mutationFn: () => finishInterview(sessionId),
        onSuccess: () => navigate(`/interview/${sessionId}/result`),
        onError: (err) => setError(toApiError(err).message),
    });

    /** Releases the camera and mic. A live indicator that never goes out alarms people. */
    const teardown = useCallback(() => {
        if (monitorRef.current !== null) {
            cancelAnimationFrame(monitorRef.current);
            monitorRef.current = null;
        }
        recorderRef.current?.state === "recording" && recorderRef.current.stop();
        recorderRef.current = null;
        streamRef.current?.getTracks().forEach((track) => track.stop());
        streamRef.current = null;
        void audioContextRef.current?.close();
        audioContextRef.current = null;
        window.speechSynthesis?.cancel();
    }, []);

    useEffect(() => teardown, [teardown]);

    // Join the call: one permission prompt for camera and mic together.
    useEffect(() => {
        let cancelled = false;

        (async () => {
            try {
                const stream = await navigator.mediaDevices.getUserMedia({
                    video: true,
                    audio: true,
                });
                if (cancelled) {
                    stream.getTracks().forEach((track) => track.stop());
                    return;
                }
                streamRef.current = stream;
                if (videoRef.current) videoRef.current.srcObject = stream;
                setPhase("asking");
            } catch {
                setPhase("blocked");
            }
        })();

        return () => {
            cancelled = true;
        };
    }, []);

    /** Speaks the question, then opens the mic. */
    const ask = useCallback((text: string | null) => {
        const begin = () => setPhase("listening");

        if (!text || !("speechSynthesis" in window)) {
            begin();
            return;
        }

        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.onend = begin;
        // If speech synthesis fails silently we must still open the mic,
        // otherwise the call stalls with nobody listening.
        utterance.onerror = begin;
        window.speechSynthesis.speak(utterance);
    }, []);

    useEffect(() => {
        if (phase !== "asking" || !turn?.question) return;
        ask(turn.question_audio_text ?? turn.question.question);
    }, [phase, turn, ask]);

    /** Records until the candidate stops talking. */
    useEffect(() => {
        if (phase !== "listening" || !streamRef.current) return;

        const stream = streamRef.current;
        const audioOnly = new MediaStream(stream.getAudioTracks());
        const recorder = new MediaRecorder(audioOnly);
        recorderRef.current = recorder;
        chunksRef.current = [];

        recorder.ondataavailable = (event) => {
            if (event.data.size > 0) chunksRef.current.push(event.data);
        };

        recorder.onstop = () => {
            const recording = new Blob(chunksRef.current, { type: recorder.mimeType });
            if (recording.size > 0) {
                setPhase("submitting");
                audioMutation.mutate(recording);
            } else {
                setPhase("asking");
            }
        };

        recorder.start();

        const context = new AudioContext();
        audioContextRef.current = context;
        const analyser = context.createAnalyser();
        analyser.fftSize = 2048;
        context.createMediaStreamSource(audioOnly).connect(analyser);

        const samples = new Float32Array(analyser.fftSize);
        const startedAt = performance.now();
        let hasSpoken = false;
        let quietSince: number | null = null;
        let stopped = false;

        const finishTurn = () => {
            if (stopped) return;
            stopped = true;
            if (recorder.state === "recording") recorder.stop();
        };

        const monitor = () => {
            analyser.getFloatTimeDomainData(samples);

            let sum = 0;
            for (const sample of samples) sum += sample * sample;
            const rms = Math.sqrt(sum / samples.length);
            setLevel(rms);

            const now = performance.now();

            if (rms > SILENCE_THRESHOLD) {
                hasSpoken = true;
                quietSince = null;
            } else if (hasSpoken) {
                quietSince ??= now;
                if (now - quietSince > SILENCE_MS) {
                    finishTurn();
                    return;
                }
            }

            if (now - startedAt > MAX_TURN_MS) {
                finishTurn();
                return;
            }

            monitorRef.current = requestAnimationFrame(monitor);
        };

        monitorRef.current = requestAnimationFrame(monitor);

        return () => {
            stopped = true;
            if (monitorRef.current !== null) {
                cancelAnimationFrame(monitorRef.current);
                monitorRef.current = null;
            }
            if (recorder.state === "recording") recorder.stop();
            void context.close();
            audioContextRef.current = null;
        };
        // Re-arms once per question; audioMutation is stable enough for this.
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [phase, turn?.question?.question]);

    function toggleMute() {
        const track = streamRef.current?.getAudioTracks()[0];
        if (!track) return;
        track.enabled = !track.enabled;
        setIsMuted(!track.enabled);
    }

    function toggleCamera() {
        const track = streamRef.current?.getVideoTracks()[0];
        if (!track) return;
        track.enabled = !track.enabled;
        setIsCameraOff(!track.enabled);
    }

    function hangUp() {
        teardown();
        finishMutation.mutate();
    }

    if (isLoading || !turn) {
        return (
            <div className="space-y-4 py-10">
                <Skeleton className="h-6 w-40" />
                <Skeleton className="h-[60vh] w-full" />
            </div>
        );
    }

    if (phase === "blocked") {
        return (
            <div className="flex h-full flex-col items-center justify-center gap-4 py-16 text-center">
                <TriangleAlert className="h-10 w-10 text-destructive" />
                <h2 className="text-2xl font-semibold">Camera and microphone needed</h2>
                <p className="max-w-md text-muted-foreground">
                    This interview runs as a call, so it needs your camera and mic.
                    Allow access in your browser, then reload to join.
                </p>
                <button
                    onClick={() => window.location.reload()}
                    className="mt-2 rounded-md bg-primary px-6 py-3 font-medium text-primary-foreground transition hover:opacity-90"
                >
                    Try again
                </button>
            </div>
        );
    }

    const questionNumber = Math.min(turn.answered_count + 1, turn.total_questions);
    const isFinished = phase === "finished" || turn.question === null;

    return (
        <div className="flex h-full flex-col py-6">
            <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">
                    Question {questionNumber} of {turn.total_questions}
                </span>
                <StatusPill phase={phase} lastScore={lastScore} submittingSeconds={submittingSeconds} />
            </div>

            {error && (
                <div className="mt-4 flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 p-3 text-sm">
                    <TriangleAlert className="mt-0.5 h-4 w-4 shrink-0" />
                    <span>{error}</span>
                </div>
            )}

            {/* The call stage. */}
            <div className="relative mt-4 flex-1 overflow-hidden rounded-2xl bg-neutral-900 text-white">
                <div className="flex h-full flex-col items-center justify-center px-8 text-center">
                    <div
                        className={`flex h-24 w-24 items-center justify-center rounded-full bg-primary/20 ring-4 transition-all ${
                            phase === "asking"
                                ? "ring-primary animate-pulse"
                                : "ring-white/10"
                        }`}
                    >
                        <span className="text-3xl font-semibold">AI</span>
                    </div>
                    <p className="mt-4 text-sm text-white/60">Interviewer</p>

                    {isFinished ? (
                        <h2 className="mt-8 max-w-2xl text-2xl font-medium">
                            That was the last question. Thanks for your time.
                        </h2>
                    ) : (
                        <h2 className="mt-8 max-w-2xl text-2xl leading-relaxed font-medium">
                            {turn.question?.question}
                        </h2>
                    )}
                </div>

                {/* Self-view. Never uploaded — it is here so the call feels real. */}
                <div className="absolute right-4 bottom-4 h-36 w-56 overflow-hidden rounded-xl border border-white/15 bg-black shadow-lg">
                    <video
                        ref={videoRef}
                        autoPlay
                        muted
                        playsInline
                        className={`h-full w-full scale-x-[-1] object-cover ${
                            isCameraOff ? "invisible" : ""
                        }`}
                    />
                    {isCameraOff && (
                        <div className="absolute inset-0 flex items-center justify-center text-white/40">
                            <VideoOff className="h-6 w-6" />
                        </div>
                    )}

                    {phase === "listening" && !isMuted && (
                        <div className="absolute bottom-2 left-2 flex items-center gap-1.5 rounded-full bg-black/60 px-2 py-1 text-xs">
                            <span className="h-2 w-2 animate-pulse rounded-full bg-red-500" />
                            <MicLevel level={level} />
                        </div>
                    )}
                </div>
            </div>

            {/* Call controls. There is no way to type an answer, by design. */}
            <div className="mt-4 flex items-center justify-center gap-3">
                <button
                    onClick={toggleMute}
                    aria-label={isMuted ? "Unmute" : "Mute"}
                    className={`rounded-full border p-4 transition ${
                        isMuted ? "bg-destructive text-white" : "hover:bg-accent"
                    }`}
                >
                    {isMuted ? <MicOff className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
                </button>

                <button
                    onClick={toggleCamera}
                    aria-label={isCameraOff ? "Turn camera on" : "Turn camera off"}
                    className={`rounded-full border p-4 transition ${
                        isCameraOff ? "bg-destructive text-white" : "hover:bg-accent"
                    }`}
                >
                    {isCameraOff ? (
                        <VideoOff className="h-5 w-5" />
                    ) : (
                        <Video className="h-5 w-5" />
                    )}
                </button>

                <button
                    onClick={hangUp}
                    disabled={finishMutation.isPending}
                    aria-label="End interview"
                    className="inline-flex items-center gap-2 rounded-full bg-destructive px-6 py-4 font-medium text-white transition hover:opacity-90 disabled:opacity-50"
                >
                    {finishMutation.isPending ? (
                        <Loader2 className="h-5 w-5 animate-spin" />
                    ) : (
                        <PhoneOff className="h-5 w-5" />
                    )}
                    {isFinished ? "See my result" : "End interview"}
                </button>
            </div>
        </div>
    );
}

function StatusPill({
    phase,
    lastScore,
    submittingSeconds,
}: {
    phase: CallPhase;
    lastScore: number | null;
    submittingSeconds: number;
}) {
    const label: Record<CallPhase, string> = {
        connecting: "Connecting…",
        asking: "Interviewer is speaking",
        listening: "Listening — pause when you are done",
        submitting: "Scoring your answer…",
        finished: "Interview complete",
        blocked: "",
    };

    return (
        <span className="flex items-center gap-3">
            {lastScore !== null && phase !== "submitting" && (
                <span className="rounded-full bg-accent px-3 py-1 text-xs font-medium">
                    Last answer {Math.round(lastScore)}/100
                </span>
            )}
            <span className="flex items-center gap-2 text-muted-foreground">
                {(phase === "submitting" || phase === "connecting") && (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                )}
                {phase === "submitting" && submittingSeconds >= 15
                    ? `Transcribing and scoring your answer… ${submittingSeconds}s`
                    : label[phase]}
            </span>
        </span>
    );
}

/** A live meter, so a candidate can see they are actually being heard. */
function MicLevel({ level }: { level: number }) {
    const bars = 4;
    const active = Math.min(bars, Math.ceil((level / 0.08) * bars));

    return (
        <span className="flex items-end gap-0.5">
            {Array.from({ length: bars }, (_, index) => (
                <span
                    key={index}
                    className={`w-0.5 rounded-sm transition-all ${
                        index < active ? "bg-green-400" : "bg-white/25"
                    }`}
                    style={{ height: `${4 + index * 3}px` }}
                />
            ))}
        </span>
    );
}
