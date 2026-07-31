import { Outlet } from "react-router-dom";
import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuLabel,
    DropdownMenuSeparator,
    DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";

import {
    Bell,
    BriefcaseBusiness,
    LogOut,
    MessageSquareMore,
    Search,
    Settings,
    User,
    Bookmark,
    FileText,
} from "lucide-react";

export default function MainPageLayout() {
    return (
        <main className="min-h-screen bg-background">

            {/* Header */}
            <header className="border-b bg-background">
                <div className="mx-auto flex h-16 max-w-[1700px] items-center justify-between px-16 xl:px-28">

                    {/* Left */}
                    <div className="flex items-center gap-12">

                        {/* Logo */}
                        <div className="flex items-center gap-2">
                            <BriefcaseBusiness className="h-7 w-7 text-primary" />
                            <span className="text-2xl font-bold">
                                Interbyu
                            </span>
                        </div>

                        {/* Search */}
                        <div className="relative w-[600px]">
                            <Search className="absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-muted-foreground" />

                            <input
                                type="text"
                                placeholder="Search jobs, companies, or skills..."
                                className="h-11 w-full rounded-full border bg-muted/40 pl-12 pr-4 text-sm outline-none transition focus:border-primary focus:bg-background"
                            />
                        </div>

                    </div>

                    {/* Right */}
                    <div className="flex items-center gap-3">

                        {/* Messages */}
                        <button className="flex h-10 w-10 items-center justify-center rounded-full transition hover:bg-muted">
                            <MessageSquareMore className="h-5 w-5" />
                        </button>

                        {/* Notifications */}
                        <button className="relative flex h-10 w-10 items-center justify-center rounded-full transition hover:bg-muted">
                            <Bell className="h-5 w-5" />
                            <span className="absolute right-2 top-2 h-2 w-2 rounded-full bg-red-500" />
                        </button>

                        <div className="mx-1 h-6 w-px bg-border" />

                        {/* Profile */}
                        <DropdownMenu>

                            <DropdownMenuTrigger asChild>

                                <button className="flex h-10 w-10 items-center justify-center rounded-full bg-primary font-semibold text-primary-foreground transition hover:opacity-90">
                                    GG
                                </button>

                            </DropdownMenuTrigger>

                            <DropdownMenuContent
                                align="end"
                                className="w-64"
                            >

                                <DropdownMenuLabel>

                                    <div className="flex flex-col">

                    <span className="font-semibold">
                        Glyzel Galagar
                    </span>

                                        <span className="text-xs text-muted-foreground">
                        glyzel@example.com
                    </span>

                                    </div>

                                </DropdownMenuLabel>

                                <DropdownMenuSeparator />

                                <DropdownMenuItem>
                                    <User className="mr-2 h-4 w-4" />
                                    Profile
                                </DropdownMenuItem>

                                <DropdownMenuItem>
                                    <FileText className="mr-2 h-4 w-4" />
                                    My Applications
                                </DropdownMenuItem>

                                <DropdownMenuItem>
                                    <Bookmark className="mr-2 h-4 w-4" />
                                    Saved Jobs
                                </DropdownMenuItem>

                                <DropdownMenuItem>
                                    <Settings className="mr-2 h-4 w-4" />
                                    Settings
                                </DropdownMenuItem>

                                <DropdownMenuSeparator />

                                <DropdownMenuItem className="text-red-600 focus:text-red-600">
                                    <LogOut className="mr-2 h-4 w-4" />
                                    Logout
                                </DropdownMenuItem>

                            </DropdownMenuContent>

                        </DropdownMenu>

                    </div>

                </div>
            </header>

            {/* Page Content */}
            <section className="h-[calc(100vh-64px)] overflow-hidden">
                <div className="mx-auto h-full max-w-[1700px] px-16 py-6 xl:px-28">
                    <Outlet />
                </div>
            </section>

        </main>
    );
}