export type EmploymentType = "fulltime" | "parttime" | "contract" | "internship";
export type ExperienceLevel = "internship" | "entry" | "associate" | "mid" | "senior";
export type DatePosted = "today" | "week" | "month";

export interface JobSummary {
    id: string;
    external_job_id: string;
    provider: string;
    title: string;
    company: string;
    company_logo_url: string | null;
    location: string | null;
    is_remote: boolean;
    employment_type: string | null;
    experience_level: string | null;
    salary_text: string | null;
    skills: string[];
    description_preview: string | null;
    posted_at: string | null;
    source_url: string | null;
    publisher: string | null;
    is_saved: boolean;
}

export interface JobDetail extends JobSummary {
    description: string;
    requirements: string[];
    benefits: string[];
    salary_min: number | null;
    salary_max: number | null;
    salary_currency: string | null;
    city: string | null;
    country: string | null;
}

export interface JobSearchResponse {
    items: JobSummary[];
    page: number;
    has_more: boolean;
    /** Set when the provider was unavailable and results came from our store. */
    stale_as_of: string | null;
    cached: boolean;
}

export interface JobFilters {
    q: string;
    country: string;
    employmentType: EmploymentType | "";
    experience: ExperienceLevel | "";
    datePosted: DatePosted | "";
    remoteOnly: boolean;
    page: number;
}

export const EMPTY_FILTERS: JobFilters = {
    q: "",
    country: "",
    employmentType: "",
    experience: "",
    datePosted: "",
    remoteOnly: false,
    page: 1,
};
