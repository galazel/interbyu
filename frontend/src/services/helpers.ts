export interface CountryOption {
    label: string;
    value: string;
}

const COUNTRY_CODES = [
    "AF", "AL", "DZ", "AD", "AO", "AG", "AR", "AM", "AU", "AT", "AZ",
    "BS", "BH", "BD", "BB", "BY", "BE", "BZ", "BJ", "BT", "BO", "BA",
    "BW", "BR", "BN", "BG", "BF", "BI", "KH", "CM", "CA", "CV", "CF",
    "TD", "CL", "CN", "CO", "KM", "CG", "CD", "CR", "HR", "CU", "CY",
    "CZ", "DK", "DJ", "DM", "DO", "EC", "EG", "SV", "GQ", "ER", "EE",
    "SZ", "ET", "FJ", "FI", "FR", "GA", "GM", "GE", "DE", "GH", "GR",
    "GD", "GT", "GN", "GW", "GY", "HT", "HN", "HU", "IS", "IN", "ID",
    "IR", "IQ", "IE", "IL", "IT", "JM", "JP", "JO", "KZ", "KE", "KI",
    "KR", "KW", "KG", "LA", "LV", "LB", "LS", "LR", "LY", "LI", "LT",
    "LU", "MG", "MW", "MY", "MV", "ML", "MT", "MH", "MR", "MU", "MX",
    "FM", "MD", "MC", "MN", "ME", "MA", "MZ", "MM", "NA", "NR", "NP",
    "NL", "NZ", "NI", "NE", "NG", "MK", "NO", "OM", "PK", "PW", "PA",
    "PG", "PY", "PE", "PH", "PL", "PT", "QA", "RO", "RU", "RW", "KN",
    "LC", "VC", "WS", "SM", "ST", "SA", "SN", "RS", "SC", "SL", "SG",
    "SK", "SI", "SB", "SO", "ZA", "ES", "LK", "SD", "SR", "SE", "CH",
    "SY", "TW", "TJ", "TZ", "TH", "TL", "TG", "TO", "TT", "TN", "TR",
    "TM", "TV", "UG", "UA", "AE", "GB", "US", "UY", "UZ", "VU", "VA",
    "VE", "VN", "YE", "ZM", "ZW",
];

const FALLBACK: CountryOption[] = [
    { label: "🇦🇺 Australia", value: "au" },
    { label: "🇨🇦 Canada", value: "ca" },
    { label: "🇵🇭 Philippines", value: "ph" },
    { label: "🇸🇬 Singapore", value: "sg" },
    { label: "🇺🇸 United States", value: "us" },
];

function flagEmoji(code: string): string {
    return code
        .toUpperCase()
        .replace(/./g, (char) => String.fromCodePoint(127397 + char.charCodeAt(0)));
}

/**
 * Localized country list built from the browser's own Intl data — no network
 * request, so no CORS failures and no third-party dependency.
 */
export async function getAllCountries(): Promise<CountryOption[]> {
    try {
        const regionNames = new Intl.DisplayNames(["en"], { type: "region" });

        return COUNTRY_CODES.map((code) => ({
            label: `${flagEmoji(code)} ${regionNames.of(code) ?? code}`,
            value: code.toLowerCase(),
        })).sort((a, b) => a.label.localeCompare(b.label));
    } catch {
        return FALLBACK;
    }
}
