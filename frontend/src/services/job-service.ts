import { apiClient } from "@/services/api-client";
import type { JobDetail, JobFilters, JobSearchResponse, JobSummary } from "@/types/job";

/**
 * All job data comes from our backend, never from a provider directly.
 * The provider key, caching and rate limiting live server-side.
 */
export async function searchJobs(filters: JobFilters): Promise<JobSearchResponse> {
    const params: Record<string, string | number | boolean> = {
        q: filters.q.trim() || "developer",
        page: filters.page,
    };

    if (filters.country) params.country = filters.country;
    if (filters.employmentType) params.employment_type = filters.employmentType;
    if (filters.experience) params.experience = filters.experience;
    if (filters.datePosted) params.date_posted = filters.datePosted;
    if (filters.remoteOnly) params.remote_only = true;

    const { data } = await apiClient.get<JobSearchResponse>("/api/jobs/search", { params });
    return data;
}

export async function getJob(jobId: string): Promise<JobDetail> {
    const { data } = await apiClient.get<JobDetail>(`/api/jobs/${jobId}`);
    return data;
}

export async function saveJob(jobId: string): Promise<void> {
    await apiClient.put(`/api/jobs/${jobId}/save`);
}

export async function unsaveJob(jobId: string): Promise<void> {
    await apiClient.delete(`/api/jobs/${jobId}/save`);
}

export async function listSavedJobs(): Promise<JobSummary[]> {
    const { data } = await apiClient.get<JobSummary[]>("/api/jobs/saved");
    return data;
}

export type InteractionKind = "view" | "save" | "apply_clicked" | "practice_started";

/** Fire-and-forget: analytics must never break the click it is measuring. */
export function recordInteraction(jobId: string, kind: InteractionKind): void {
    apiClient
        .post(`/api/jobs/${jobId}/interactions`, null, { params: { kind } })
        .catch(() => undefined);
}
