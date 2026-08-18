# Deploying Interbyu

## The short version

```bash
cp backend/.env.example backend/.env
```

Put a working `GROQ_API_KEY` in `backend/.env`, set `AUTH_MODE=demo`, then:

```bash
docker compose -f docker-compose.prod.yml up -d --build
```

The app is on <http://localhost>. The web container proxies `/api-proxy` to the
API, so everything is one origin and there is no CORS to configure.

---

## What you must provide

| Setting | Required? | Without it |
|---|---|---|
| `GROQ_API_KEY` | **Yes** | Nothing AI-powered works. Screening, questions and scoring all fail. There is no offline mode. |
| Postgres | **Yes** | Supplied by compose. Point `DATABASE_URL` elsewhere for a managed database. |
| `AUTH_MODE` | Yes, pick one | `demo` = no sign-in. `cognito` = real accounts, and the three `COGNITO_*` values become required. |
| `JSEARCH_API_KEY` | No | Job search serves eight seeded sample postings. Everything downstream still works. |
| `REDIS_URL` | No | Job responses are not cached. Supplied by compose. |
| `QDRANT_ENABLED` | No | Resume indexing is skipped. Screening does not need it. |

`GROQ_API_KEY` is the only hard blocker. Everything else has a working default
or a documented degradation.

---

## The two auth modes

### `AUTH_MODE=demo` — no sign-in

The browser generates a UUID once, keeps it in `localStorage`, and sends it as
`X-Demo-Id`. The server resolves it to a durable anonymous user, so each
browser keeps its own resumes, interviews and history across visits.

**It is an identity, not a credential.** There is no password and no
verification: anyone holding the id is that user. Use it for a demo or a
portfolio deployment, never for real candidate data.

The frontend's `VITE_AUTH_MODE` must match the backend's `AUTH_MODE`. In
compose both are driven from the single `AUTH_MODE` variable.

### `AUTH_MODE=cognito` — real accounts

Set `COGNITO_REGION`, `COGNITO_USER_POOL_ID` and `COGNITO_CLIENT_ID`. Until
all three are present, every protected route returns 503 — deliberately, so a
misconfigured deploy fails loudly instead of quietly serving everyone as one
shared user.

Switching modes needs a **frontend rebuild**: Vite inlines `VITE_*` values into
the bundle at build time, so changing the container's environment afterwards
has no effect.

---

## Checking a deployment

```bash
curl http://localhost/healthz
```

```json
{
  "status": "ok",
  "llm_configured": true,
  "auth_mode": "demo",
  "auth_ready": true,
  "jobs": "sample"
}
```

- `llm_configured: false` — no Groq key. Nothing AI-powered will work.
- `auth_ready: false` — `AUTH_MODE=cognito` with the Cognito values missing.
  Protected routes are returning 503.
- `jobs: "sample"` — no JSearch key, serving seeded postings.

Sample postings are identifiable everywhere: their ids start with `sample-`
and they are stored with the provider `sample`, so they stay distinguishable
after you add a real key.

---

## Migrations

The `migrate` service runs `alembic upgrade head` and exits before the API
starts, so a fresh volume comes up with a schema rather than 500s. To run it
by hand:

```bash
docker compose -f docker-compose.prod.yml run --rm migrate
```

---

## Notes that will save you time

**First request is slow.** Whisper and the embedding model download on first
use. They are cached on the `model_cache` volume, so this happens once — unless
you delete the volume.

**Voice answers need ffmpeg.** It is installed in the API image. Speech-to-text
runs server-side with Whisper; text-to-speech runs in the browser with the
built-in `SpeechSynthesis` API, so no audio files are generated or stored.
Typed answers work regardless — audio is an optional layer, never a requirement.

**Uploads are not persisted.** Resumes are spooled to a temp file, parsed, and
deleted; the extracted text is what is stored. Answer recordings are
transcribed and discarded. Neither needs object storage.

**Ports.** `WEB_PORT` changes the published port (default 80). Postgres and
Redis are deliberately not published to the host in the production compose file.

**Secrets.** `backend/.env` is read at runtime via `env_file` and is excluded
from the image by `.dockerignore`. Never bake it into a layer. Note that any
`VITE_*` value **is** public — it ships inside the JS bundle. That is why the
JSearch and Groq keys live only on the backend.
