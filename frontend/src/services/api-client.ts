import axios from "axios";

/**
 * Single axios instance for the Interbyu backend.
 *
 * No provider API keys live in the frontend. Anything that needs a secret goes
 * through the backend, which owns the key, the cache and the rate limits.
 */
export const apiClient = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000",
    headers: { "Content-Type": "application/json" },
});

let authTokenProvider: (() => Promise<string | null>) | null = null;
let demoIdProvider: (() => string | null) | null = null;

/**
 * Registered once by the auth layer; keeps token storage out of this module.
 *
 * Async because the provider may have to refresh an expired token first.
 */
export function setAuthTokenProvider(provider: () => Promise<string | null>) {
    authTokenProvider = provider;
}

/** Registered only in demo mode, where there is no token to send. */
export function setDemoIdProvider(provider: () => string | null) {
    demoIdProvider = provider;
}

apiClient.interceptors.request.use(async (config) => {
    const token = await authTokenProvider?.();
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }

    const demoId = demoIdProvider?.();
    if (demoId) {
        config.headers["X-Demo-Id"] = demoId;
    }

    return config;
});

export type ApiError = {
    status: number;
    code?: string;
    message: string;
};

export function toApiError(error: unknown): ApiError {
    if (axios.isAxiosError(error)) {
        const detail = error.response?.data?.detail;
        return {
            status: error.response?.status ?? 0,
            code: error.response?.data?.code,
            message:
                typeof detail === "string"
                    ? detail
                    : error.message || "Something went wrong.",
        };
    }
    return { status: 0, message: "Something went wrong." };
}
