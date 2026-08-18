import {
    Select,
    SelectContent,
    SelectGroup,
    SelectItem,
    SelectTrigger,
    SelectValue,
} from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import { X } from "lucide-react";
import type { JobFilters } from "@/types/job";
import { EMPTY_FILTERS } from "@/types/job";

const datePostedOptions = [
    { label: "Past 24 hours", value: "today" },
    { label: "Past week", value: "week" },
    { label: "Past month", value: "month" },
] as const;

const experienceOptions = [
    { label: "Internship", value: "internship" },
    { label: "Entry Level", value: "entry" },
    { label: "Associate", value: "associate" },
    { label: "Mid Level", value: "mid" },
    { label: "Senior Level", value: "senior" },
] as const;

const employmentTypeOptions = [
    { label: "Full-time", value: "fulltime" },
    { label: "Part-time", value: "parttime" },
    { label: "Contract", value: "contract" },
    { label: "Internship", value: "internship" },
] as const;

const workSetupOptions = [
    { label: "Remote only", value: "remote" },
    { label: "Any setup", value: "any" },
] as const;

import type { CountryOption } from "@/services/helpers";

/** Base UI emits null when a select is cleared; our filters use "" for unset. */
const asString = (value: unknown): string => (typeof value === "string" ? value : "");

interface JobFiltersBarProps {
    filters: JobFilters;
    countries: CountryOption[];
    isLoadingCountries: boolean;
    isFetching: boolean;
    onChange: <K extends keyof JobFilters>(key: K, value: JobFilters[K]) => void;
    onReset: () => void;
}

export function JobFiltersBar({
    filters,
    countries,
    isLoadingCountries,
    isFetching,
    onChange,
    onReset,
}: JobFiltersBarProps) {
    const activeChips = buildChips(filters, countries);

    return (
        <div className="flex flex-col gap-3">
            <div className="flex flex-wrap items-center gap-3">
                <Select
                    value={filters.datePosted}
                    onValueChange={(value) =>
                        onChange("datePosted", asString(value) as JobFilters["datePosted"])
                    }
                >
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

                <Select
                    value={filters.remoteOnly ? "remote" : "any"}
                    onValueChange={(value) => onChange("remoteOnly", asString(value) === "remote")}
                >
                    <SelectTrigger className="w-44">
                        <SelectValue placeholder="Work Setup" />
                    </SelectTrigger>
                    <SelectContent>
                        <SelectGroup>
                            {workSetupOptions.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                <Select
                    value={filters.experience}
                    onValueChange={(value) =>
                        onChange("experience", asString(value) as JobFilters["experience"])
                    }
                >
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

                <Select
                    value={filters.employmentType}
                    onValueChange={(value) =>
                        onChange("employmentType", asString(value) as JobFilters["employmentType"])
                    }
                >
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

                <Select
                    value={filters.country}
                    onValueChange={(value) => onChange("country", asString(value))}
                    disabled={isLoadingCountries}
                >
                    <SelectTrigger className="w-48">
                        <SelectValue placeholder={isLoadingCountries ? "Loading..." : "Country"} />
                    </SelectTrigger>
                    <SelectContent className="max-h-60 overflow-y-auto">
                        <SelectGroup>
                            {countries.map((item) => (
                                <SelectItem key={item.value} value={item.value}>
                                    {item.label}
                                </SelectItem>
                            ))}
                        </SelectGroup>
                    </SelectContent>
                </Select>

                {isFetching && <Spinner className="size-5 text-muted-foreground" />}
            </div>

            {activeChips.length > 0 && (
                <div className="flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                    <span>Applied Filters:</span>

                    {activeChips.map((chip) => (
                        <span
                            key={chip.key}
                            className="inline-flex items-center gap-1 rounded-full bg-secondary px-3 py-1 text-xs text-secondary-foreground"
                        >
                            {chip.label}
                            <button
                                type="button"
                                aria-label={`Remove ${chip.label} filter`}
                                onClick={() => onChange(chip.key, chip.clearedValue as never)}
                                className="rounded-full outline-none focus-visible:ring-2 focus-visible:ring-ring"
                            >
                                <X className="h-3 w-3 cursor-pointer" />
                            </button>
                        </span>
                    ))}

                    <button
                        onClick={onReset}
                        className="ml-2 text-xs font-medium text-primary hover:underline"
                    >
                        Clear All
                    </button>
                </div>
            )}
        </div>
    );
}

type Chip = {
    key: keyof JobFilters;
    label: string;
    clearedValue: JobFilters[keyof JobFilters];
};

function buildChips(filters: JobFilters, countries: CountryOption[]): Chip[] {
    const chips: Chip[] = [];

    if (filters.datePosted) {
        chips.push({
            key: "datePosted",
            label: datePostedOptions.find((o) => o.value === filters.datePosted)?.label ?? "",
            clearedValue: EMPTY_FILTERS.datePosted,
        });
    }
    if (filters.remoteOnly) {
        chips.push({ key: "remoteOnly", label: "Remote only", clearedValue: false });
    }
    if (filters.experience) {
        chips.push({
            key: "experience",
            label: experienceOptions.find((o) => o.value === filters.experience)?.label ?? "",
            clearedValue: EMPTY_FILTERS.experience,
        });
    }
    if (filters.employmentType) {
        chips.push({
            key: "employmentType",
            label:
                employmentTypeOptions.find((o) => o.value === filters.employmentType)?.label ?? "",
            clearedValue: EMPTY_FILTERS.employmentType,
        });
    }
    if (filters.country) {
        chips.push({
            key: "country",
            label: countries.find((c) => c.value === filters.country)?.label ?? filters.country,
            clearedValue: EMPTY_FILTERS.country,
        });
    }

    return chips;
}
