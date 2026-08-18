import {
    createContext,
    useCallback,
    useContext,
    useEffect,
    useMemo,
    useState,
    type ReactNode,
} from "react";
import { useNavigate } from "react-router-dom";
import {
    currentProfile,
    getDemoId,
    getIdToken,
    isAuthConfigured,
    isDemoMode,
    resetDemoId,
    signOut,
    type UserProfile,
} from "@/lib/auth";
import { setAuthTokenProvider, setDemoIdProvider } from "@/services/api-client";

interface AuthContextValue {
    user: UserProfile | null;
    isAuthenticated: boolean;
    isConfigured: boolean;
    /** True until the stored session has been read, to avoid a sign-in flash. */
    isLoading: boolean;
    /** True when there is no sign-in and the user is an anonymous guest. */
    isDemo: boolean;
    /** Sends the visitor to the sign-in form; the form performs the sign-in. */
    login: (returnTo?: string) => void;
    logout: () => void;
    refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<UserProfile | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const navigate = useNavigate();

    const demo = isDemoMode();

    const refresh = useCallback(async () => {
        if (demo) {
            // Everyone is signed in as a guest, and stays that way across reloads.
            setUser({ sub: getDemoId(), name: "Guest" });
            setIsLoading(false);
            return;
        }
        setUser(await currentProfile());
        setIsLoading(false);
    }, [demo]);

    useEffect(() => {
        // The api client asks per request rather than holding a value, so a
        // stale closure can never send an expired token or a discarded id.
        setAuthTokenProvider(() => (demo ? Promise.resolve(null) : getIdToken()));
        setDemoIdProvider(() => (demo ? getDemoId() : null));
        void refresh();
    }, [demo, refresh]);

    const value = useMemo<AuthContextValue>(
        () => ({
            user,
            isAuthenticated: user !== null,
            isConfigured: demo || isAuthConfigured(),
            isLoading,
            isDemo: demo,
            login: (returnTo) => {
                if (demo) return;
                const target = returnTo ?? window.location.pathname + window.location.search;
                navigate(`/login?returnTo=${encodeURIComponent(target)}`);
            },
            logout: () => {
                if (demo) {
                    // No session to end. Starting a new guest identity is the
                    // closest equivalent, and makes the demo resettable.
                    setUser({ sub: resetDemoId(), name: "Guest" });
                    return;
                }
                void signOut().then(() => {
                    setUser(null);
                    navigate("/");
                });
            },
            refresh,
        }),
        [user, demo, isLoading, navigate, refresh],
    );

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error("useAuth must be used inside an AuthProvider");
    }
    return context;
}
