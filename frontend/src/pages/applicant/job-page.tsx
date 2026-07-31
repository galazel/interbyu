import {
    Select,
    SelectContent,
    SelectGroup,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import {
    Field,
    FieldGroup,
    FieldLabel,
    FieldSet,
} from "@/components/ui/field";
import { Skeleton } from "@/components/ui/skeleton";
import { useQuery } from "@tanstack/react-query";
import { getAllJobs } from "@/services/job-service";
import { getAllCountries } from "@/services/helpers";
import { useEffect, useState } from "react";
import {
    ExternalLink,
    Bot,
    Bookmark,
    Building2,
    MapPin,
    Banknote,
    Clock3,
    X,
} from "lucide-react";
import { Spinner } from "@/components/ui/spinner";

const datePostedOptions = [
    { label: "Past 24 hours", value: "24h" },
    { label: "Past week", value: "week" },
    { label: "Past month", value: "month" },
];

const workSetupOptions = [
    { label: "Remote", value: "remote" },
    { label: "On-site / Hybrid", value: "onsite" },
];

const experienceOptions = [
    { label: "Internship", value: "internship" },
    { label: "Entry Level", value: "entry" },
    { label: "Associate", value: "associate" },
    { label: "Mid Level", value: "mid" },
    { label: "Senior Level", value: "senior" },
];

const employmentTypeOptions = [
    { label: "Full-time", value: "fulltime" },
    { label: "Part-time", value: "parttime" },
    { label: "Contract", value: "contract" },
    { label: "Internship", value: "internship" },
];

const companyOptions = [
    { label: "Google", value: "google" },
    { label: "Microsoft", value: "microsoft" },
    { label: "Amazon", value: "amazon" },
    { label: "Accenture", value: "accenture" },
    { label: "IBM", value: "ibm" },
];

export default function JobPage() {
    // Filter States
    const [datePosted, setDatePosted] = useState("");
    const [selectedWorkSetups, setSelectedWorkSetups] = useState([]);
    const [experienceLevel, setExperienceLevel] = useState("");
    const [employmentType, setEmploymentType] = useState("");
    const [country, setCountry] = useState("");
    const [company, setCompany] = useState("");

    // Selected Job State
    const [selectedJob, setSelectedJob] = useState(null);

    // Fetch Countries
    const { data: countryOptions = [], isLoading: isLoadingCountries } = useQuery({
        queryKey: ["countries"],
        queryFn: getAllCountries,
        staleTime: Infinity,
    });

    const activeCountryLabel = countryOptions.find((c) => c.value === country)?.label || "";
    const activeCompanyLabel = companyOptions.find((c) => c.value === company)?.label || "";

    // Fetch Jobs (getAllJobs returns formatted array directly)
    const { data: jobs = [], isLoading: isLoadingJobs, isFetching } = useQuery({
        queryKey: [
            "jobs",
            {
                datePosted,
                selectedWorkSetups,
                experienceLevel,
                employmentType,
                country,
                company,
            },
        ],
        queryFn: () =>
            getAllJobs({
                role: "developer",
                company: activeCompanyLabel,
                countryLabel: activeCountryLabel,
                datePosted,
                workSetups: selectedWorkSetups,
                employmentType,
            }),
        keepPreviousData: true,
    });

    // Synchronize selected job with fetched array
    useEffect(() => {
        if (jobs.length > 0) {
            if (!selectedJob || !jobs.some((j) => j.job_id === selectedJob.job_id)) {
                setSelectedJob(jobs[0]);
            }
        } else {
            setSelectedJob(null);
        }
    }, [jobs, selectedJob]);

    const handleWorkSetupToggle = (value) => {
        setSelectedWorkSetups((prev) =>
            prev.includes(value)
                ? prev.filter((item) => item !== value)
                : [...prev, value]
        );
    };

    const clearAllFilters = () => {
        setDatePosted("");
        setSelectedWorkSetups([]);
        setExperienceLevel("");
        setEmploymentType("");
        setCountry("");
        setCompany("");
    };

    const hasActiveFilters =
        datePosted ||
        selectedWorkSetups.length > 0 ||
        experienceLevel ||
        employmentType ||
        country ||
        company;

    const isLoading = isLoadingJobs || isLoadingCountries;

    return (
        <section className="flex h-full flex-col gap-4 p-6">
            {/* Filters Bar */}
            <div className="flex flex-wrap items-center gap-3">

                {/* Date Posted */}
                <Select value={datePosted} onValueChange={setDatePosted}>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Date Posted" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectGroup>
                            {datePostedOptions.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Work Setup */}
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue
                            placeholder={
                                selectedWorkSetups.length > 0
                                    ? `Work Setup (${selectedWorkSetups.length})`
                                    : "Work Setup"
                            }
                        />
                    </SelectTrigger>
                    <SelectContent>
                        <FieldSet className="p-3">
                            <FieldGroup className="gap-3">
                                {workSetupOptions.map((item) => (
                                    <Field key={item.value} orientation="horizontal">
                                        <Checkbox
                                            id={item.value}
                                            checked={selectedWorkSetups.includes(item.value)}
                                            onCheckedChange={() => handleWorkSetupToggle(item.value)}
                                        />
                                        <FieldLabel htmlFor={item.value}>
                                            {item.label}
                                        </FieldLabel>
                                    </Field>
                                ))}
                            </FieldGroup>
                        </FieldSet>
                    </SelectContent>
                </Select>

                {/* Experience Level */}
                <Select value={experienceLevel} onValueChange={setExperienceLevel}>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Experience Level" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectGroup>
                            {experienceOptions.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Employment Type */}
                <Select value={employmentType} onValueChange={setEmploymentType}>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Employment Type" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectGroup>
                            {employmentTypeOptions.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Country */}
                <Select value={country} onValueChange={setCountry} disabled={isLoadingCountries}>
                    <SelectTrigger className="w-48">
                        <SelectValue placeholder={isLoadingCountries ? "Loading..." : "Country"} />
                    </SelectTrigger>
                    <SelectContent className="max-h-60 overflow-y-auto">
                        <SelectGroup>
                            {countryOptions.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Company */}
                <Select value={company} onValueChange={setCompany}>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Company" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectGroup>
                            {companyOptions.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {isFetching && !isLoading && (
                    <Spinner className="size-5 text-muted-foreground" />
                )}
            </div>

            {/* Applied Filter Badges */}
            {hasActiveFilters && (
                <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                    <span>Applied Filters:</span>

                    {datePosted && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground">
                            {datePostedOptions.find((d) => d.value === datePosted)?.label}
                            <X className="h-3 w-3 cursor-pointer" onClick={() => setDatePosted("")} />
                        </span>
                    )}

                    {selectedWorkSetups.map((setup) => (
                        <span key={setup} className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground">
                            {workSetupOptions.find((w) => w.value === setup)?.label}
                            <X className="h-3 w-3 cursor-pointer" onClick={() => handleWorkSetupToggle(setup)} />
                        </span>
                    ))}

                    {experienceLevel && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground">
                            {experienceOptions.find((e) => e.value === experienceLevel)?.label}
                            <X className="h-3 w-3 cursor-pointer" onClick={() => setExperienceLevel("")} />
                        </span>
                    )}

                    {employmentType && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground">
                            {employmentTypeOptions.find((e) => e.value === employmentType)?.label}
                            <X className="h-3 w-3 cursor-pointer" onClick={() => setEmploymentType("")} />
                        </span>
                    )}

                    {country && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground">
                            {countryOptions.find((c) => c.value === country)?.label}
                            <X className="h-3 w-3 cursor-pointer" onClick={() => setCountry("")} />
                        </span>
                    )}

                    {company && (
                        <span className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground">
                            {companyOptions.find((c) => c.value === company)?.label}
                            <X className="h-3 w-3 cursor-pointer" onClick={() => setCompany("")} />
                        </span>
                    )}

                    <button
                        onClick={clearAllFilters}
                        className="ml-2 text-xs font-medium text-primary hover:underline"
                    >
                        Clear All
                    </button>
                </div>
            )}

            {/* Main Content Area */}
            {isLoading ? (
                <div className="grid flex-1 grid-cols-12 gap-4 overflow-hidden">
                    {/* Job List Skeleton */}
                    <aside className="col-span-4 space-y-4 overflow-y-auto rounded-lg border bg-white p-4 no-scrollbar">
                        {[...Array(5)].map((_, i) => (
                            <div key={i} className="flex gap-4 rounded-lg border p-4">
                                <Skeleton className="h-14 w-14 shrink-0 rounded-md" />
                                <div className="space-y-2 flex-1">
                                    <Skeleton className="h-4 w-3/4" />
                                    <Skeleton className="h-3 w-1/2" />
                                    <Skeleton className="h-3 w-2/3" />
                                    <Skeleton className="h-3 w-1/3" />
                                </div>
                            </div>
                        ))}
                    </aside>

                    {/* Job Details Skeleton */}
                    <main className="col-span-8 overflow-y-auto rounded-lg border bg-white p-8 no-scrollbar">
                        <div className="flex gap-6">
                            <Skeleton className="h-20 w-20 rounded-lg shrink-0" />
                            <div className="flex-1 space-y-3">
                                <Skeleton className="h-8 w-2/3" />
                                <Skeleton className="h-5 w-1/3" />
                                <Skeleton className="h-4 w-1/4" />
                                <div className="flex gap-2 pt-2">
                                    <Skeleton className="h-6 w-20 rounded-full" />
                                    <Skeleton className="h-6 w-20 rounded-full" />
                                    <Skeleton className="h-6 w-24 rounded-full" />
                                </div>
                            </div>
                        </div>

                        <div className="mt-8 flex gap-4">
                            <Skeleton className="h-12 w-44 rounded-md" />
                            <Skeleton className="h-12 w-40 rounded-md" />
                            <Skeleton className="h-12 w-32 rounded-md" />
                        </div>

                        <div className="mt-10 space-y-4">
                            <Skeleton className="h-6 w-36" />
                            <Skeleton className="h-4 w-full" />
                            <Skeleton className="h-4 w-full" />
                            <Skeleton className="h-4 w-5/6" />
                        </div>
                    </main>
                </div>
            ) : (
                <div className="grid flex-1 grid-cols-12 gap-4 overflow-hidden">
                    {/* Job Sidebar */}
                    <aside className="col-span-4 overflow-y-auto rounded-lg border bg-white no-scrollbar">
                        {jobs.length === 0 ? (
                            <div className="p-8 text-center text-sm text-muted-foreground">
                                No jobs found matching your criteria.
                            </div>
                        ) : (
                            jobs.map((job) => (
                                <button
                                    key={job.job_id}
                                    onClick={() => setSelectedJob(job)}
                                    className={`w-full border-b p-5 text-left transition hover:bg-muted ${
                                        selectedJob?.job_id === job.job_id
                                            ? "bg-muted"
                                            : ""
                                    }`}
                                >
                                    <div className="flex gap-4">
                                        <img
                                            src={
                                                job.employer_logo ||
                                                "https://placehold.co/60x60"
                                            }
                                            alt={job.employer_name}
                                            className="h-14 w-14 rounded-md border object-contain"
                                        />

                                        <div className="min-w-0 flex-1">
                                            <h3 className="line-clamp-2 font-semibold">
                                                {job.job_title}
                                            </h3>

                                            <p className="mt-1 flex items-center gap-2 text-sm text-muted-foreground">
                                                <Building2 className="h-4 w-4 shrink-0" />
                                                {job.employer_name}
                                            </p>

                                            <p className="mt-1 flex items-center gap-2 text-sm text-muted-foreground">
                                                <MapPin className="h-4 w-4 shrink-0" />
                                                {job.job_location}
                                            </p>

                                            {job.job_salary_string && (
                                                <p className="mt-1 flex items-center gap-2 text-sm font-medium text-emerald-600">
                                                    <Banknote className="h-4 w-4 shrink-0" />
                                                    {job.job_salary_string}
                                                </p>
                                            )}

                                            <p className="mt-2 flex items-center gap-2 text-xs text-muted-foreground">
                                                <Clock3 className="h-3 w-3 shrink-0" />
                                                {job.job_posted_at}
                                            </p>
                                        </div>
                                    </div>
                                </button>
                            ))
                        )}
                    </aside>

                    {/* Main Job Details View */}
                    <main className="col-span-8 overflow-y-auto rounded-lg border bg-white p-8 no-scrollbar">
                        {!selectedJob ? (
                            <div className="flex h-full items-center justify-center text-muted-foreground">
                                Select a job to view details
                            </div>
                        ) : (
                            <>
                                {/* Job Header */}
                                <div className="flex gap-6">
                                    <img
                                        src={
                                            selectedJob.employer_logo ||
                                            "https://placehold.co/80x80"
                                        }
                                        alt={selectedJob.employer_name}
                                        className="h-20 w-20 rounded-lg border object-contain"
                                    />

                                    <div className="flex-1">
                                        <h1 className="text-3xl font-bold">
                                            {selectedJob.job_title}
                                        </h1>

                                        <p className="mt-2 text-lg">
                                            {selectedJob.employer_name}
                                        </p>

                                        <p className="text-muted-foreground">
                                            {selectedJob.job_location}
                                        </p>

                                        <div className="mt-4 flex flex-wrap gap-2">
                                            <span className="rounded-full border px-3 py-1 text-sm">
                                                {selectedJob.job_employment_type}
                                            </span>

                                            {selectedJob.job_is_remote && (
                                                <span className="rounded-full border px-3 py-1 text-sm bg-blue-50 text-blue-700 border-blue-200">
                                                    Remote
                                                </span>
                                            )}

                                            {selectedJob.job_salary_string && (
                                                <span className="rounded-full border px-3 py-1 text-sm bg-emerald-50 text-emerald-700 border-emerald-200 font-medium">
                                                    {selectedJob.job_salary_string}
                                                </span>
                                            )}
                                        </div>
                                    </div>
                                </div>

                                {/* Action Controls */}
                                <div className="mt-8 flex flex-wrap gap-4">
                                    <a
                                        href={selectedJob.job_apply_link}
                                        target="_blank"
                                        rel="noreferrer"
                                        className="inline-flex items-center gap-2 rounded-md bg-primary px-6 py-3 text-primary-foreground transition hover:opacity-90"
                                    >
                                        <ExternalLink className="h-4 w-4" />
                                        Apply on {selectedJob.job_publisher}
                                    </a>

                                    <button className="inline-flex items-center gap-2 rounded-md border px-6 py-3 transition hover:bg-muted">
                                        <Bot className="h-4 w-4" />
                                        Practice Interview
                                    </button>

                                    <button className="inline-flex items-center gap-2 rounded-md border px-6 py-3 transition hover:bg-muted">
                                        <Bookmark className="h-4 w-4" />
                                        Save Job
                                    </button>
                                </div>

                                {/* Job Description */}
                                <section className="mt-10">
                                    <h2 className="mb-4 text-xl font-semibold">
                                        Job Description
                                    </h2>

                                    <div className="whitespace-pre-line leading-7 text-muted-foreground">
                                        {selectedJob.job_description}
                                    </div>
                                </section>

                                {/* Benefits Section */}
                                {selectedJob.job_benefits_strings?.length > 0 && (
                                    <section className="mt-10">
                                        <div className="mb-4 flex items-center gap-2">
                                            <Bookmark className="h-5 w-5" />
                                            <h2 className="text-xl font-semibold">
                                                Benefits
                                            </h2>
                                        </div>

                                        <div className="flex flex-wrap gap-2">
                                            {selectedJob.job_benefits_strings.map(
                                                (benefit) => (
                                                    <span
                                                        key={benefit}
                                                        className="rounded-full border bg-muted px-3 py-2 text-sm"
                                                    >
                                                        {benefit}
                                                    </span>
                                                )
                                            )}
                                        </div>
                                    </section>
                                )}
                            </>
                        )}
                    </main>
                </div>
            )}
        </section>
    );
}