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
import {useQuery} from "@tanstack/react-query";
import {getAllJobs} from "../../../src/services/job-service"
import { useEffect, useState } from "react";
import {
    ExternalLink,
    Bot,
    Bookmark,
    Building2,
    MapPin,
    BriefcaseBusiness,
    Banknote,
    Clock3,
    LoaderIcon
} from "lucide-react";
import { Spinner } from "@/components/ui/spinner"

const datePosted = [
    { label: "Past 24 hours", value: "24h" },
    { label: "Past week", value: "week" },
    { label: "Past month", value: "month" },
];

const workSetups = [
    { label: "Remote", value: "remote" },
    { label: "Hybrid", value: "hybrid" },
    { label: "On-site", value: "onsite" },
];

const experienceLevels = [
    { label: "Internship", value: "internship" },
    { label: "Entry Level", value: "entry" },
    { label: "Associate", value: "associate" },
    { label: "Mid Level", value: "mid" },
    { label: "Senior Level", value: "senior" },
    { label: "Lead", value: "lead" },
];

const employmentTypes = [
    { label: "Full-time", value: "fulltime" },
    { label: "Part-time", value: "parttime" },
    { label: "Contract", value: "contract" },
    { label: "Temporary", value: "temporary" },
    { label: "Internship", value: "internship" },
];

const countries = [
    { label: "Philippines", value: "ph" },
    { label: "United States", value: "us" },
    { label: "Canada", value: "ca" },
    { label: "Australia", value: "au" },
    { label: "Singapore", value: "sg" },
];

const companies = [
    { label: "Google", value: "google" },
    { label: "Microsoft", value: "microsoft" },
    { label: "Amazon", value: "amazon" },
    { label: "Accenture", value: "accenture" },
    { label: "IBM", value: "ibm" },
];

export default function JobPage() {

    const { data, isLoading, refetch } = useQuery({
        queryKey: ['jobs'],
        queryFn: getAllJobs,
    });
    const jobs = data?.data?.data?.jobs ?? [];

    useEffect(() => {
        if (jobs.length > 0 && !selectedJob) {
            setSelectedJob(jobs[0]);
        }
    }, [jobs]);

    const [selectedJob, setSelectedJob] = useState(null);

    if (isLoading) {
        return (
            <div className="flex h-full items-center justify-center">
                <Spinner className="size-8"/>
            </div>
        );
    }

    console.log(data?.data?.data?.jobs)

    return (
        <section className="flex h-full flex-col gap-4 p-6">

            {/* Filters */}
            <div className="flex flex-wrap gap-3">

                {/* Date Posted */}
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Date Posted" />
                    </SelectTrigger>

                    <SelectContent>
                        <SelectGroup>
                            {datePosted.map((item) => (
                                <SelectItem
                                    key={item.value}
                                    value={item.value}
                                >
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Work Setup */}
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Work Setup" />
                    </SelectTrigger>

                    <SelectContent>
                        <FieldSet className="p-3">
                            <FieldGroup className="gap-3">
                                {workSetups.map((item) => (
                                    <Field
                                        key={item.value}
                                        orientation="horizontal"
                                    >
                                        <Checkbox
                                            id={item.value}
                                            name={item.value}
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
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Experience Level" />
                    </SelectTrigger>

                    <SelectContent>
                        <SelectGroup>
                            {experienceLevels.map((item) => (
                                <SelectItem
                                    key={item.value}
                                    value={item.value}
                                >
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Employment Type */}
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Employment Type" />
                    </SelectTrigger>

                    <SelectContent>
                        <SelectGroup>
                            {employmentTypes.map((item) => (
                                <SelectItem
                                    key={item.value}
                                    value={item.value}
                                >
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Country */}
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Country" />
                    </SelectTrigger>

                    <SelectContent>
                        <SelectGroup>
                            {countries.map((item) => (
                                <SelectItem
                                    key={item.value}
                                    value={item.value}
                                >
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {/* Company */}
                <Select>
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Company" />
                    </SelectTrigger>

                    <SelectContent>
                        <SelectGroup>
                            {companies.map((item) => (
                                <SelectItem
                                    key={item.value}
                                    value={item.value}
                                >
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

            </div>

            {/* Applied Filters */}
            <div className="flex flex-wrap gap-2">
                Applied Filters
            </div>

            {/* Main Content */}
            <div className="grid flex-1 grid-cols-12 gap-4 overflow-hidden">

                {/* Job List */}
                <aside className="col-span-4 overflow-y-auto rounded-lg border bg-white no-scrollbar">

                    {jobs.map((job) => (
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
                                        <p className="mt-1 flex items-center gap-2 text-sm font-medium">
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
                    ))}

                </aside>

                {/* Job Details */}
                <main className="col-span-8 overflow-y-auto rounded-lg border bg-white p-8 no-scrollbar">

                    {!selectedJob ? (
                        <div className="flex h-full items-center justify-center">
                            Select a job
                        </div>
                    ) : (
                        <>

                            {/* Header */}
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
                                            <span className="rounded-full border px-3 py-1 text-sm">
                                Remote
                            </span>
                                        )}

                                        {selectedJob.job_salary_string && (
                                            <span className="rounded-full border px-3 py-1 text-sm">
                                {selectedJob.job_salary_string}
                            </span>
                                        )}

                                    </div>

                                </div>

                            </div>

                            {/* Buttons */}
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

                            {/* Description */}
                            <section className="mt-10">

                                <h2 className="mb-4 text-xl font-semibold">
                                    Job Description
                                </h2>

                                <div className="whitespace-pre-line leading-7">
                                    {selectedJob.job_description}
                                </div>

                            </section>

                            {/* Benefits */}
                            {selectedJob.job_benefits_strings?.length > 0 && (
                                <section className="mt-10">

                                    <div className="mb-4 flex items-center gap-2">
                                        <Bookmark className="h-5 w-5" />
                                        <h2 className="text-xl font-semibold">
                                            Benefits
                                        </h2>
                                    </div>

                                    <div className="flex flex-wrap gap-2">

                                        {selectedJob.job_benefits_strings.map((benefit) => (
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

                        </>
                    )}

                </main>

            </div>

        </section>
    );
}