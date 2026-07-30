# ComfyRunner API Server

Backend API for the ComfyRunner desktop application. FastAPI service for authentication, billing, and LLM prompt generation (OpenAI or OpenAI-compatible providers).

## Architecture

- **Desktop Client**: Electron + React
- **Backend Server**: Python + FastAPI (this package)

The client communicates with the backend via HTTP. The backend:
- Handles user authentication (JWT)
- Validates requests and enforces rate limits
- Proxies LLM requests to OpenAI (or compatible APIs)
- Never exposes API keys to the client

## Features

- User authentication (register, login, JWT, Google OAuth)
- LLM prompt generation and AI chat (streaming / non-streaming)
- Stripe subscriptions and usage limits
- Rate limiting per user
- Environment-based configuration

## Setup

### Prerequisites

- Python 3.10+
- PostgreSQL (local or Supabase)

### Installation

```bash
cd api-server
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your keys. See `.env.example` for the full list.

Minimal required variables:

```bash
OPENAI_API_KEY=sk-...
JWT_SECRET=change-me-min-32-chars
RESEND_API_KEY=re_...
EMAIL_FROM_ADDRESS=noreply@example.com
GOOGLE_OAUTH_CLIENT_ID=...
GOOGLE_OAUTH_CLIENT_SECRET=...
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/comfyrunner
```

Optional local Postgres via Docker:

```bash
docker compose up -d
```

Run migrations:

```bash
alembic upgrade head
```

### Run

```bash
python run.py
```

Server listens on `http://127.0.0.1:8001` by default.

## Environment variables

| Variable | Required | Default / example | Description |
|----------|----------|-------------------|-------------|
| `OPENAI_API_KEY` | Yes | — | OpenAI API key |
| `JWT_SECRET` | Yes | — | JWT signing secret (≥32 chars) |
| `RESEND_API_KEY` | Yes | — | Resend email API key |
| `EMAIL_FROM_ADDRESS` | Yes | — | From address for transactional email |
| `GOOGLE_OAUTH_CLIENT_ID` | Yes | — | Google OAuth client ID |
| `GOOGLE_OAUTH_CLIENT_SECRET` | Yes | — | Google OAuth client secret |
| `DATABASE_URL` | Yes | `postgresql://postgres:postgres@localhost:5432/comfyrunner` | Postgres connection string |
| `PORT` | No | `8001` | Listen port |
| `INTERNAL_SERVICE_TOKEN` | No | — | Shared secret for workflow-server → API calls |
| `STRIPE_*` | No | — | Billing (see `.env.example`) |
| `ENABLE_DEBUG_ENDPOINTS` | No | `false` | OAuth debug routes (keep off in production) |

For Supabase, use the pooler URL with `sslmode=require`. See `docs/database/`.

## Main endpoints

- `POST /auth/register` — register
- `POST /auth/login` — login (JWT)
- `GET /auth/me` — current user
- `POST /api/chat` — AI chat
- Prompt generation routes under `/prompts` (used by the workflow server)

## Security

- Never commit `.env`
- Keep `ENABLE_DEBUG_ENDPOINTS=false` in production
- Rotate secrets if they were ever committed or shared
