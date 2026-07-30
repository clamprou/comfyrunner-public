# ComfyRunner

Desktop application for running ComfyUI generative workflows — text-to-image, text-to-video, and image-to-video — with LLM-powered prompt generation, authentication, and subscription-backed platform AI.

Built as a full-stack generative AI product: Electron client, dual FastAPI backends, ComfyUI orchestration, and optional OpenAI / OpenAI-compatible local LLMs.

## Highlights

- **LLM prompt generation** — turn a short concept into multi-clip video prompts via platform AI, a user OpenAI key, or a custom OpenAI-compatible endpoint (e.g. Ollama)
- **ComfyUI workflow runtime** — schedule and execute image/video generation pipelines locally
- **Auth & billing** — JWT auth, Google OAuth, Stripe subscriptions, usage limits for platform AI
- **Desktop packaging** — Electron app with bundled workflow server and optional YouTube upload after generation

## Architecture

```
┌──────────────────────────┐
│  Electron + React client │
│  (Vite / Tailwind)       │
└────────────┬─────────────┘
             │
     ┌───────┴────────┐
     ▼                ▼
┌─────────────┐  ┌──────────────────┐
│ api-server  │  │ workflow-server  │
│ FastAPI     │  │ FastAPI          │
│ :8001       │  │ :8000            │
│             │  │                  │
│ Auth, JWT   │  │ ComfyUI client   │
│ OpenAI/LLM  │  │ Schedulers       │
│ Stripe      │  │ Local SQLite     │
│ Supabase PG │  │ Prompt orchestration
└─────────────┘  └──────────────────┘
```

| Component | Path | Role |
|-----------|------|------|
| Desktop client | `src/`, `electron/` | UI, auth context, workflow creation |
| Auth & AI API | `api-server/` | JWT, OAuth, Stripe, LLM prompt API |
| Workflow runtime | `workflow-server/` | ComfyUI execution, scheduling, local LLM options |
| Marketing site | `comfyrunner-web/` | Next.js web presence |

For the prompt-generation path (concept → LLM → multi-clip prompts), see [`docs/PROMPT_GENERATION_FLOW.md`](./docs/PROMPT_GENERATION_FLOW.md).

## Prerequisites

- Node.js 18+
- Python 3.10+
- FFmpeg on `PATH` (multi-clip video concatenation)
- Optional: local [ComfyUI](https://github.com/comfyanonymous/ComfyUI) for generation
- Optional: PostgreSQL / Supabase for the API server

## Setup

```bash
npm install
pip install -r workflow-server/requirements.txt
pip install -r api-server/requirements.txt
```

Copy env templates and fill in your values (never commit real secrets):

```bash
cp .env.example .env
cp api-server/.env.example api-server/.env
```

Minimal `api-server/.env` needs OpenAI (or compatible) credentials, `JWT_SECRET`, email (Resend), Google OAuth, and `DATABASE_URL`. See the example file for the full list.

## Development

```bash
npm run dev
```

This starts the Vite renderer, Electron shell, and auth/AI server. For the local ComfyUI workflow server:

```bash
npm run dev:comfyui
```

Individual scripts:

| Script | Purpose |
|--------|---------|
| `npm run dev:renderer` | Vite UI |
| `npm run dev:electron` | Electron shell |
| `npm run dev:auth` | Auth & AI API (`:8001`) |
| `npm run dev:comfyui` | Workflow server (`:8000`) |

## Build

```bash
npm run build
```

Produces a Windows installer via electron-builder. See [`docs/deployment/DESKTOP_PACKAGING.md`](./docs/deployment/DESKTOP_PACKAGING.md).

## Project structure

```
├── electron/           # Main process, preload, Python server spawning
├── src/                # React renderer
├── workflow-server/    # ComfyUI workflows, schedulers, local LLM
├── api-server/         # Auth, Stripe, OpenAI/LLM routes
├── comfyrunner-web/    # Next.js marketing site
├── docs/               # Architecture and setup guides
└── models/             # Model config placeholders
```

## Documentation

- [`docs/README.md`](./docs/README.md) — index
- [`docs/PROMPT_GENERATION_FLOW.md`](./docs/PROMPT_GENERATION_FLOW.md) — LLM prompt pipeline
- [`docs/database/`](./docs/database/) — Postgres / Supabase / Alembic
- [`docs/integrations/`](./docs/integrations/) — Stripe, OAuth, domains
- [`docs/deployment/`](./docs/deployment/) — Railway and desktop packaging
- [`api-server/README.md`](./api-server/README.md) — API server details

## Security notes

- API keys and secrets live only in local `.env` files (gitignored)
- The desktop client does not call OpenAI or payment providers directly
- Service-to-service calls use a shared internal token (`AI_API_INTERNAL_TOKEN` / `INTERNAL_SERVICE_TOKEN`)

## License

ISC — Christos Lamproy
