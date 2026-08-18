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
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/contexts/auth-context";
import {
    authErrorMessage,
    confirmSignUp,
    isAuthConfigured,
    resendConfirmationCode,
    signIn,
    signUp,
} from "@/lib/auth";

/**
 * Registration is two steps because Cognito emails a confirmation code. The
 * second step is its own view rather than its own route, so a reload during
 * confirmation does not lose the email the code was sent to.
 */
export function RegisterPage() {
    const [searchParams] = useSearchParams();
    const navigate = useNavigate();
    const { refresh } = useAuth();

    const [step, setStep] = useState<"details" | "confirm">(
        searchParams.get("confirm") ? "confirm" : "details",
    );
    const [fullName, setFullName] = useState("");
    const [email, setEmail] = useState(searchParams.get("email") ?? "");
    const [password, setPassword] = useState("");
    const [code, setCode] = useState("");
    const [error, setError] = useState<string | null>(null);
    const [notice, setNotice] = useState<string | null>(null);
    const [isSubmitting, setIsSubmitting] = useState(false);

    const configured = isAuthConfigured();

    async function handleRegister(event: FormEvent) {
        event.preventDefault();
        setError(null);
        setIsSubmitting(true);

        try {
            const { needsConfirmation } = await signUp(email, password, fullName || undefined);

            if (needsConfirmation) {
                setStep("confirm");
                setNotice(`We sent a confirmation code to ${email}.`);
                return;
            }

            // The pool auto-confirms, so there is nothing to wait for.
            await signIn(email, password);
            await refresh();
            navigate("/", { replace: true });
        } catch (caught) {
            setError(authErrorMessage(caught));
        } finally {
            setIsSubmitting(false);
        }
    }

    async function handleConfirm(event: FormEvent) {
        event.preventDefault();
        setError(null);
        setIsSubmitting(true);

        try {
            await confirmSignUp(email, code);

            // Sign in straight away when we still hold the password; otherwise
            // (arrived here from the login form) send them back to sign in.
            if (password) {
                await signIn(email, password);
                await refresh();
                navigate("/", { replace: true });
            } else {
                navigate("/login", { replace: true });
            }
        } catch (caught) {
            setError(authErrorMessage(caught));
        } finally {
            setIsSubmitting(false);
        }
    }

    async function handleResend() {
        setError(null);
        setNotice(null);
        try {
            await resendConfirmationCode(email);
            setNotice(`We sent another code to ${email}.`);
        } catch (caught) {
            setError(authErrorMessage(caught));
        }
    }

    return (
        <div className="flex min-h-svh items-center justify-center p-6">
            <Card className="w-full max-w-sm">
                <CardHeader>
                    <CardTitle>
                        {step === "details" ? "Create an account" : "Confirm your email"}
                    </CardTitle>
                    <CardDescription>
                        {step === "details"
                            ? "Save jobs, practise interviews and keep your results."
                            : "Enter the code we emailed you."}
                    </CardDescription>
                </CardHeader>

                <form onSubmit={step === "details" ? handleRegister : handleConfirm}>
                    <CardContent>
                        {!configured && (
                            <Alert variant="destructive" className="mb-6">
                                <AlertCircle />
                                <AlertDescription>
                                    Registration is unavailable: set
                                    VITE_COGNITO_USER_POOL_ID and VITE_COGNITO_CLIENT_ID.
                                </AlertDescription>
                            </Alert>
                        )}

                        {error && (
                            <Alert variant="destructive" className="mb-6">
                                <AlertCircle />
                                <AlertDescription>{error}</AlertDescription>
                            </Alert>
                        )}

                        {notice && !error && (
                            <Alert className="mb-6">
                                <AlertDescription>{notice}</AlertDescription>
                            </Alert>
                        )}

                        {step === "details" ? (
                            <FieldGroup>
                                <Field>
                                    <FieldLabel htmlFor="fullName">Full name</FieldLabel>
                                    <Input
                                        id="fullName"
                                        autoComplete="name"
                                        value={fullName}
                                        onChange={(event) => setFullName(event.target.value)}
                                        disabled={!configured || isSubmitting}
                                    />
                                </Field>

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
                                        autoComplete="new-password"
                                        required
                                        value={password}
                                        onChange={(event) => setPassword(event.target.value)}
                                        disabled={!configured || isSubmitting}
                                    />
                                    <FieldDescription>
                                        Must meet your user pool's password policy.
                                    </FieldDescription>
                                </Field>
                            </FieldGroup>
                        ) : (
                            <FieldGroup>
                                <Field>
                                    <FieldLabel htmlFor="code">Confirmation code</FieldLabel>
                                    <Input
                                        id="code"
                                        inputMode="numeric"
                                        autoComplete="one-time-code"
                                        required
                                        value={code}
                                        onChange={(event) => setCode(event.target.value)}
                                        disabled={isSubmitting}
                                    />
                                    <FieldDescription>
                                        <button
                                            type="button"
                                            onClick={handleResend}
                                            className="underline underline-offset-4"
                                        >
                                            Send a new code
                                        </button>
                                    </FieldDescription>
                                </Field>
                            </FieldGroup>
                        )}
                    </CardContent>

                    <CardFooter className="mt-6 flex-col gap-4">
                        <Button
                            type="submit"
                            className="w-full"
                            disabled={!configured || isSubmitting}
                        >
                            {isSubmitting && <Loader2 className="animate-spin" />}
                            {step === "details" ? "Create account" : "Confirm"}
                        </Button>

                        <p className="text-sm text-muted-foreground">
                            Already have an account?{" "}
                            <Link to="/login" className="underline underline-offset-4">
                                Sign in
                            </Link>
                        </p>
                    </CardFooter>
                </form>
            </Card>
        </div>
    );
}

export default RegisterPage;
