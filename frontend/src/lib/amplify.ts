/**
 * Amplify configuration for the Cognito user pool.
 *
 * Amplify talks to the user pool API directly (SRP), so there is no Hosted UI
 * domain and no redirect. The app client must be a public client with no
 * secret — a browser cannot hold one, and Amplify does not send one.
 *
 * The pool id and client id are public values. The backend is what makes them
 * safe: it verifies every token's signature, issuer and audience before
 * trusting a single claim.
 */

import { Amplify } from "aws-amplify";

const userPoolId = import.meta.env.VITE_COGNITO_USER_POOL_ID;
const userPoolClientId = import.meta.env.VITE_COGNITO_CLIENT_ID;

export const isAmplifyConfigured = Boolean(userPoolId && userPoolClientId);

if (isAmplifyConfigured) {
    Amplify.configure({
        Auth: {
            Cognito: {
                userPoolId,
                userPoolClientId,
                loginWith: { email: true },
            },
        },
    });
}
