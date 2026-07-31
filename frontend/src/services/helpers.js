/**
 * Returns a complete, localized list of world countries with ISO-2 codes.
 * Uses browser-native Intl API to prevent CORS and network errors completely.
 */
export async function getAllCountries() {
    try {
        const countryCodes = [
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
            "VE", "VN", "YE", "ZM", "ZW"
        ];

        const regionNames = new Intl.DisplayNames(["en"], { type: "region" });

        return countryCodes
            .map((code) => {
                const name = regionNames.of(code) || code;
                return {
                    label: `${getCountryEmoji(code)} ${name}`,
                    value: code.toLowerCase(),
                };
            })
            .sort((a, b) => a.label.localeCompare(b.label));
    } catch (error) {
        return getDefaultCountries();
    }
}

function getCountryEmoji(code) {
    return code
        .toUpperCase()
        .replace(/./g, (char) =>
            String.fromCodePoint(127397 + char.charCodeAt(0))
        );
}

function getDefaultCountries() {
    return [
        { label: "🇦🇺 Australia", value: "au" },
        { label: "🇨🇦 Canada", value: "ca" },
        { label: "🇵🇭 Philippines", value: "ph" },
        { label: "🇸🇬 Singapore", value: "sg" },
        { label: "🇺🇸 United States", value: "us" },
    ];
}