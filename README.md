# SlotSathi

AI-powered booking management for sports turfs and courts. Phitron final project.

**Status:** the backend foundation is ready. Booking, payment and AI features are not
built yet. See [progress.md](progress.md) for the current state.

## Problem

Venue owners often handle bookings by phone and notebook, which can lead to double
bookings, missed payments and no clear daily revenue figure. This is an assumption
that still has to be validated with real venue owners.

**Target customers:** small and medium venues with about 2 to 8 courts.

## Planned features

Court booking without overlaps, dynamic pricing, SSLCommerz payments and refunds,
membership discounts, admin dashboard, AI assistant (Bangla and English) with
tool calling and RAG, and an MCP server.

**Roles:** admin, staff, player.

## Technology

Python 3.12, FastAPI, uv, Pydantic v2, SQLAlchemy 2 (async), PostgreSQL with
pgvector, pytest, Ruff, MyPy.

## Local setup

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

Run these from the repository root:

```powershell
copy .env.example .env
```

Open `.env` and set `DATABASE_URL` and `JWT_SECRET_KEY`. Then:

```powershell
uv sync --directory Backend
```

```powershell
uv run --directory Backend uvicorn app.main:app --reload
```

- API docs: <http://127.0.0.1:8000/docs>
- Health: `GET /api/v1/health`
- Database readiness: `GET /api/v1/health/ready` (503 until PostgreSQL is reachable)

Docker Compose setup is not available yet. It arrives with the database phase.

## Environment variables

All variables are listed in [.env.example](.env.example).

- Always required: `DATABASE_URL`, `JWT_SECRET_KEY` (32+ characters).
- Also required when `APP_ENV=production`: LLM, embedding, SSLCommerz, payment URL
  and `FRONTEND_URL` settings.

## Tests and checks

```powershell
uv run --directory Backend pytest
```

```powershell
uv run --directory Backend ruff check .
```

```powershell
uv run --directory Backend mypy app
```

## Error format

```json
{ "error": { "code": "RESOURCE_NOT_FOUND", "message": "The requested resource was not found" } }
```

Validation errors also carry `details` with the field name and reason.

## Design

Architecture, database plan, payment flow, AI design and open questions are in
[docs/architecture.md](docs/architecture.md).

## Business model

Planned: monthly subscription per venue, tiers by number of courts, optional setup
fee, and premium AI features later. No prices have been decided.
