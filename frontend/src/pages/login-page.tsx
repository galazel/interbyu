import { useState, type FormEvent } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { AlertCircle, Loader2 } from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
    Card,
    CardContent,
    CardDescription,
    CardFooter,
    CardHeader,
    CardTitle,
} from "@/components/ui/card";
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/contexts/auth-context";
import { authErrorMessage, isAuthConfigured, signIn } from "@/lib/auth";

export function LoginPage() {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const { refresh } = useAuth();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [error, setError] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);

    const returnTo = searchParams.get("returnTo") || "/";
    const configured = isAuthConfigured();

    async function handleSubmit(event: FormEvent) {
        event.preventDefault();
        setError(null);
        setIsSubmitting(true);

        try {
            const { isSignedIn, needsConfirmation } = await signIn(email, password);

            if (needsConfirmation) {
                // The account exists but was never confirmed. Send them to the
                // step that can finish it rather than to a dead end.
                navigate(`/register?email=${encodeURIComponent(email)}&confirm=1`);
                return;
            }

            if (isSignedIn) {
                await refresh();
                navigate(returnTo, { replace: true });
            }
        } catch (caught) {
            setError(authErrorMessage(caught));
        } finally {
            setIsSubmitting(false);
        }
    }

    return (
        <div className="flex min-h-svh items-center justify-center p-6">
            <Card className="w-full max-w-sm">
                <CardHeader>
                    <CardTitle>Sign in</CardTitle>
                    <CardDescription>
                        Sign in to save jobs and keep your interview history.
                    </CardDescription>
                </CardHeader>

                <form onSubmit={handleSubmit}>
                    <CardContent>
                        {!configured && (
                            <Alert variant="destructive" className="mb-6">
                                <AlertCircle />
                                <AlertDescription>
                                    Sign in is unavailable: set VITE_COGNITO_USER_POOL_ID
                                    and VITE_COGNITO_CLIENT_ID.
                                </AlertDescription>
                            </Alert>
                        )}

                        {error && (
                            <Alert variant="destructive" className="mb-6">
                                <AlertCircle />
                                <AlertDescription>{error}</AlertDescription>
                            </Alert>
                        )}

                        <FieldGroup>
                            <Field>
                                <FieldLabel htmlFor="email">Email</FieldLabel>
                                <Input
                                    id="email"
                                    type="email"
                                    autoComplete="email"
                                    required
                                    value={email}
                                    onChange={(event) => setEmail(event.target.value)}
                                    disabled={!configured || isSubmitting}
                                />
                            </Field>

                            <Field>
                                <FieldLabel htmlFor="password">Password</FieldLabel>
                                <Input
                                    id="password"
                                    type="password"
                                    autoComplete="current-password"
                                    required
                                    value={password}
                                    onChange={(event) => setPassword(event.target.value)}
                                    disabled={!configured || isSubmitting}
                                />
                            </Field>
                        </FieldGroup>
                    </CardContent>

                    <CardFooter className="mt-6 flex-col gap-4">
                        <Button
                            type="submit"
                            className="w-full"
                            disabled={!configured || isSubmitting}
                        >
                            {isSubmitting && <Loader2 className="animate-spin" />}
                            Sign in
                        </Button>

                        <p className="text-sm text-muted-foreground">
                            No account?{" "}
                            <Link to="/register" className="underline underline-offset-4">
                                Create one
                            </Link>
                        </p>
                    </CardFooter>
                </form>
            </Card>
        </div>
    );
}

export default LoginPage;
