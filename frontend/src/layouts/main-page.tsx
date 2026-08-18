import { Link, Outlet, useNavigate } from "react-router-dom";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuGroup,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Bookmark, BriefcaseBusiness, History, LogOut } from "lucide-react";
import { useAuth } from "@/contexts/auth-context";

export default function MainPageLayout() {
    const { user, isAuthenticated, isConfigured, isDemo, login, logout } = useAuth();
    const navigate = useNavigate();

    return (
        <main className="min-h-screen bg-background">
            <header className="border-b bg-background">
                <div className="mx-auto flex h-16 max-w-[1700px] items-center justify-between px-6 xl:px-16">
                    <Link to="/" className="flex items-center gap-2">
                        <BriefcaseBusiness className="h-7 w-7 text-primary" />
                        <span className="text-2xl font-bold">Interbyu</span>
                    </Link>

                    <div className="flex items-center gap-3">
                        {isAuthenticated && user ? (
                            <DropdownMenu>
                                <DropdownMenuTrigger
                                    aria-label="Account menu"
                                    className="flex h-10 w-10 items-center justify-center rounded-full bg-primary font-semibold text-primary-foreground transition hover:opacity-90"
                                >
                                    {initialsFor(user.name ?? user.email ?? "?")}
                                </DropdownMenuTrigger>

                                <DropdownMenuContent align="end" className="w-64">
                                    {/* DropdownMenuLabel renders a GroupLabel, which
                                        Base UI requires to sit inside a Group. */}
                                    <DropdownMenuGroup>
                                        <DropdownMenuLabel>
                                            <div className="flex flex-col">
                                                <span className="font-semibold">
                                                    {user.name ?? "Your account"}
                                                </span>
                                                <span className="text-xs text-muted-foreground">
                                                    {user.email}
                                                </span>
                                            </div>
                                        </DropdownMenuLabel>
                                    </DropdownMenuGroup>

                                    <DropdownMenuSeparator />

                                    <DropdownMenuGroup>
                                        <DropdownMenuItem onClick={() => navigate("/saved")}>
                                            <Bookmark />
                                            Saved jobs
                                        </DropdownMenuItem>
                                        <DropdownMenuItem
                                            onClick={() => navigate("/interviews")}
                                        >
                                            <History />
                                            Interview history
                                        </DropdownMenuItem>
                                    </DropdownMenuGroup>

                                    <DropdownMenuSeparator />

                                    <DropdownMenuGroup>
                                        <DropdownMenuItem variant="destructive" onClick={logout}>
                                            <LogOut />
                                            {/* There is no session to end in demo mode —
                                                the honest label is what it actually does. */}
                                            {isDemo ? "Start over as a new guest" : "Log out"}
                                        </DropdownMenuItem>
                                    </DropdownMenuGroup>
                                </DropdownMenuContent>
                            </DropdownMenu>
                        ) : (
                            <button
                                onClick={() => login()}
                                disabled={!isConfigured}
                                title={
                                    isConfigured
                                        ? undefined
                                        : "Set VITE_COGNITO_USER_POOL_ID and VITE_COGNITO_CLIENT_ID to enable sign in"
                                }
                                className="rounded-full bg-primary px-5 py-2 text-sm font-medium text-primary-foreground transition hover:opacity-90 disabled:opacity-50"
                            >
                                Sign in
                            </button>
                        )}
                    </div>
                </div>
            </header>

            <section className="h-[calc(100vh-64px)] overflow-hidden">
                <div className="mx-auto h-full max-w-[1700px] px-6 xl:px-16">
                    <Outlet />
                </div>
            </section>
        </main>
    );
}

function initialsFor(value: string): string {
    const parts = value.trim().split(/[\s@._-]+/).filter(Boolean);
    return (parts[0]?.[0] ?? "?").concat(parts[1]?.[0] ?? "").toUpperCase();
}
