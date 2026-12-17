import { apiClient } from "@/services/api-client";
import type {
    Difficulty,
    InterviewResult,
    InterviewSessionSummary,
    InterviewTurn,
} from "@/types/interview";

export async function startInterview(
    jobId: string,
    options: { resumeId?: string; difficulty?: Difficulty } = {},
): Promise<InterviewTurn> {
    const { data } = await apiClient.post<InterviewTurn>("/api/interviews", {
        job_id: jobId,
        resume_id: options.resumeId,
        difficulty: options.difficulty,
    });
    return data;
}

/** Where an interview stands. Safe on reload — the server owns the position. */
export async function getInterview(sessionId: string): Promise<InterviewTurn> {
    const { data } = await apiClient.get<InterviewTurn>(`/api/interviews/${sessionId}`);
    return data;
}

export async function submitAnswer(
    sessionId: string,
    answer: string,
): Promise<InterviewTurn> {
    const { data } = await apiClient.post<InterviewTurn>(
        `/api/interviews/${sessionId}/answers`,
        { answer },
    );
    return data;
}

export async function submitAudioAnswer(
    sessionId: string,
    recording: Blob,
): Promise<InterviewTurn> {
    const form = new FormData();
    // The extension matters: the server picks the decoder from it.
    const extension = recording.type.includes("mp4") ? "mp4" : recording.type.includes("ogg") ? "ogg" : "webm";
    form.append("audio", recording, `answer.${extension}`);

    const { data } = await apiClient.post<InterviewTurn>(
        `/api/interviews/${sessionId}/answers/audio`,
        form,
        { headers: { "Content-Type": "multipart/form-data" } },
    );
    return data;
}

export async function finishInterview(sessionId: string): Promise<InterviewResult> {
    const { data } = await apiClient.post<InterviewResult>(
        `/api/interviews/${sessionId}/finish`,
    );
    return data;
}

export async function getResult(sessionId: string): Promise<InterviewResult> {
    const { data } = await apiClient.get<InterviewResult>(
        `/api/interviews/${sessionId}/result`,
    );
    return data;
}

export async function listInterviews(jobId?: string): Promise<InterviewSessionSummary[]> {
    const { data } = await apiClient.get<InterviewSessionSummary[]>("/api/interviews", {
        params: jobId ? { job_id: jobId } : undefined,
    });
    return data;
}

export interface ScreeningResult {
    resume_id: string;
    qualified: boolean;
    simulation_id: string | null;
    practice_anyway: boolean;
    analysis: {
        qualified: boolean;
        status: string;
        overall_match_score: number;
        strengths: string[];
        weaknesses: string[];
        matched_skills: string[];
        missing_required_skills: string[];
        missing_preferred_skills: string[];
        relevant_experience: string[];
        missing_requirements: string[];
        feedback: string;
    };
    coaching: {
        summary: string;
        skill_gaps: { skill: string; severity: string; how_to_close: string }[];
        resume_improvements: { section: string; issue: string; suggestion: string }[];
        learning_path: { step: number; goal: string; estimated_weeks: number }[];
        encouragement: string;
    } | null;
}

export async function screenResume(
    file: File,
    jobId: string,
    applicant: { name: string; email: string },
): Promise<ScreeningResult> {
    const form = new FormData();
    form.append("resume", file);
    form.append("job_id", jobId);
    // The server overwrites job_applied_details from the stored posting; this
    // payload exists to satisfy the schema, not to describe the job.
    form.append(
        "applicant",
        JSON.stringify({
            applicant_name: applicant.name,
            applicant_email: applicant.email,
            job_applied_details: {
                job_id: jobId,
                job_title: "",
                employer_name: "",
                job_description: "",
            },
        }),
    );

    const { data } = await apiClient.post<ScreeningResult>("/api/resumes/screen", form, {
        headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
}
