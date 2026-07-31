import axios from "axios";

const mapDatePosted = (val) => {
    switch (val) {
        case "24h": return "today";
        case "week": return "week";
        case "month": return "month";
        default: return "all";
    }
};

const mapEmploymentType = (val) => {
    switch (val) {
        case "fulltime": return "FULLTIME";
        case "parttime": return "PARTTIME";
        case "contract": return "CONTRACTOR";
        case "internship": return "INTERN";
        default: return undefined;
    }
};

/**
 * Helper to extract salary ranges from job_description if job_salary_string is null
 */
const extractSalary = (job) => {
    if (job.job_salary_string) return job.job_salary_string;

    if (job.job_description) {
        const match = job.job_description.match(/SALARY RANGE:\s*\$([0-9,]+)\s*-\s*\$([0-9,]+)/i);
        if (match) {
            return `$${match[1]} - $${match[2]} / year`;
        }
    }
    return null;
};

export async function getAllJobs({
                                     role = "developer",
                                     company = "",
                                     countryLabel = "",
                                     datePosted = "",
                                     workSetups = [],
                                     employmentType = "",
                                     page = 1,
                                 } = {}) {
    const queryParts = [];
    if (company) queryParts.push(company);
    queryParts.push(role);
    if (countryLabel) queryParts.push(`in ${countryLabel}`);

    const searchQuery = queryParts.join(" ");

    const params = {
        query: searchQuery || "developer jobs",
        page: page,
        num_pages: 1,
    };

    if (datePosted) {
        params.date_posted = mapDatePosted(datePosted);
    }

    if (workSetups.includes("remote")) {
        params.remote_jobs_only = true;
    }

    const mappedEmpType = mapEmploymentType(employmentType);
    if (mappedEmpType) {
        params.employment_types = mappedEmpType;
    }

    const response = await axios.get("https://api.openwebninja.com/jsearch/search-v2", {
        headers: {
            "X-API-Key": import.meta.env.VITE_JSEARCH_API_KEY,
        },
        params,
    });

    // Normalize raw items array
    const rawJobs = Array.isArray(response.data?.data)
        ? response.data.data
        : Array.isArray(response.data)
            ? response.data
            : [];

    // Map fields cleanly
    const formattedJobs = rawJobs.map((job) => ({
        ...job,
        job_salary_string: extractSalary(job),
        job_is_remote: job.job_is_remote ?? false,
    }));

    return formattedJobs;
}