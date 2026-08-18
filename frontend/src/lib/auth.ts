/**
 * Amazon Cognito via Amplify (SRP), with in-app sign-in and registration.
 *
 * Amplify owns the tokens: it stores them, refreshes them, and hands out the
 * current id token on demand. Nothing here caches a token, because a cached
 * copy is how an expired token gets sent long after Amplify has replaced it.
 *
 * The password never leaves this layer — SRP proves knowledge of it without
 * transmitting it, and no client secret is involved.
 */

import {
    confirmSignUp as amplifyConfirmSignUp,
    signIn as amplifySignIn,
    signOut as amplifySignOut,
    signUp as amplifySignUp,
    fetchAuthSession,
    resendSignUpCode,
} from "aws-amplify/auth";

import { isAmplifyConfigured } from "@/lib/amplify";

const DEMO_ID_KEY = "interbyu.demo_id";

/**
 * Demo mode: no sign-in at all.
 *
 * The browser mints an opaque id once and sends it with every request; the
 * backend resolves it to a durable anonymous user. This must match the
 * backend's AUTH_MODE — the header is ignored unless the server is in demo
 * mode too.
 *
 * It is an identity, not a credential: anyone holding the id is that user.
 * Fine for a demo, not for real candidate data.
 */
export const isDemoMode = () =>
    (import.meta.env.VITE_AUTH_MODE ?? "cognito") === "demo";

export function getDemoId(): string {
    let id = localStorage.getItem(DEMO_ID_KEY);
    if (!id) {
        id = crypto.randomUUID();
        localStorage.setItem(DEMO_ID_KEY, id);
    }
    return id;
}

/** Starts a fresh anonymous identity. The old one becomes unreachable. */
export function resetDemoId(): string {
    localStorage.removeItem(DEMO_ID_KEY);
    return getDemoId();
}

export const isAuthConfigured = () => isAmplifyConfigured;

export interface UserProfile {
    sub: string;
    email?: string;
    name?: string;
}

/**
 * The id token for the current session, or null when signed out.
 *
 * Amplify refreshes it here if it has expired, which is why the api client
 * asks per request instead of holding one.
 */
export async function getIdToken(): Promise<string | null> {
    if (!isAmplifyConfigured) return null;
    try {
        const session = await fetchAuthSession();
        return session.tokens?.idToken?.toString() ?? null;
    } catch {
        return null;
    }
}

/** Display claims for the signed-in user. The backend verifies signatures. */
export async function currentProfile(): Promise<UserProfile | null> {
    if (!isAmplifyConfigured) return null;
    try {
        const session = await fetchAuthSession();
        const claims = session.tokens?.idToken?.payload;
        if (!claims?.sub) return null;

        return {
            sub: String(claims.sub),
            email: typeof claims.email === "string" ? claims.email : undefined,
            name:
                (typeof claims.name === "string" ? claims.name : undefined) ??
                (typeof claims["cognito:username"] === "string"
                    ? (claims["cognito:username"] as string)
                    : undefined),
        };
    } catch {
        return null;
    }
}

export interface SignInResult {
    isSignedIn: boolean;
    /** True when the account exists but its email was never confirmed. */
    needsConfirmation: boolean;
}

export async function signIn(email: string, password: string): Promise<SignInResult> {
    const { isSignedIn, nextStep } = await amplifySignIn({
        username: email,
        password,
    });

    return {
        isSignedIn,
        needsConfirmation: nextStep?.signInStep === "CONFIRM_SIGN_UP",
    };
}

export interface SignUpResult {
    /** Cognito emails a code unless the pool auto-confirms. */
    needsConfirmation: boolean;
}

export async function signUp(
    email: string,
    password: string,
    fullName?: string,
): Promise<SignUpResult> {
    const { nextStep } = await amplifySignUp({
        username: email,
        password,
        options: {
            userAttributes: {
                email,
                ...(fullName ? { name: fullName } : {}),
            },
        },
    });

    return { needsConfirmation: nextStep?.signUpStep === "CONFIRM_SIGN_UP" };
}

export async function confirmSignUp(email: string, code: string): Promise<void> {
    await amplifyConfirmSignUp({ username: email, confirmationCode: code });
}

export async function resendConfirmationCode(email: string): Promise<void> {
    await resendSignUpCode({ username: email });
}

export async function signOut(): Promise<void> {
    if (!isAmplifyConfigured) return;
    try {
        await amplifySignOut();
    } catch {
        // Already signed out, or the pool is unreachable. Either way the local
        // session is gone, which is what the caller asked for.
    }
}

/**
 * Cognito's own messages name internal states ("User does not exist") that we
 * do not want to hand to a stranger at a login form, and the rest are written
 * for developers rather than candidates.
 */
export function authErrorMessage(error: unknown): string {
    const name = (error as { name?: string })?.name ?? "";
    const message = (error as { message?: string })?.message ?? "";

    switch (name) {
        case "UserNotFoundException":
        case "NotAuthorizedException":
            // Deliberately identical: distinguishing them tells an attacker
            // which email addresses have accounts.
            return "That email or password is not correct.";
        case "UserNotConfirmedException":
            return "Please confirm your email before signing in.";
        case "UsernameExistsException":
            return "An account already exists for that email.";
        case "InvalidPasswordException":
            return "That password does not meet the pool's requirements.";
        case "CodeMismatchException":
            return "That confirmation code is not correct.";
        case "ExpiredCodeException":
            return "That code has expired. Request a new one.";
        case "LimitExceededException":
        case "TooManyRequestsException":
            return "Too many attempts. Please wait a moment and try again.";
        default:
            return message || "Something went wrong. Please try again.";
    }
}
