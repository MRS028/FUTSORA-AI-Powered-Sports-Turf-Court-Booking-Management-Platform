# FUTSORA

AI-powered booking management for sports turfs and courts. Phitron final project.

**Status:** authentication, venues, courts, pricing, memberships and booking are ready.
Online payment, reports and AI features are not built yet. See [progress.md](progress.md) for the current state.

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

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/) and Docker Desktop.

Run these from the repository root:

```powershell
copy .env.example .env
```

Open `.env` and set these values:

```
POSTGRES_PASSWORD=your-password
DATABASE_URL=postgresql+asyncpg://futsora:your-password@127.0.0.1:5433/futsora
TEST_DATABASE_URL=postgresql+asyncpg://futsora:your-password@127.0.0.1:5433/futsora_test
JWT_SECRET_KEY=a-random-string-of-at-least-32-characters
```

Start PostgreSQL (with pgvector):

```powershell
docker compose up -d --wait
```

Then install the dependencies:

```powershell
uv sync --directory Backend
```

Create the tables:

```powershell
uv run --directory Backend alembic upgrade head
```

Start the API:

```powershell
uv run --directory Backend uvicorn app.main:app --reload
```

- API docs: <http://127.0.0.1:8000/docs>
- Health: `GET /api/v1/health`
- Database readiness: `GET /api/v1/health/ready` (503 until PostgreSQL is reachable)

### Daily use (VS Code terminal)

Open the repository folder in VS Code. With Docker Desktop running:

```powershell
docker compose up -d --wait
```

```powershell
uv run --directory Backend uvicorn app.main:app --reload
```

Stop the API with `Ctrl+C` and the database with `docker compose stop`. For code
completion, choose `Backend/.venv/Scripts/python.exe` with "Python: Select Interpreter".

Docker Compose currently runs only the database. The API and embedding services are added later.

## Authentication

| Method | Path | Who |
|---|---|---|
| POST | `/api/v1/auth/register` | anyone (always creates a player) |
| POST | `/api/v1/auth/login` | anyone |
| GET | `/api/v1/auth/me` | logged in user |
| GET | `/api/v1/admin/users` | admin (`page`, `size`, `role`, `is_active`, `search`) |
| GET | `/api/v1/admin/users/{id}` | admin |
| PATCH | `/api/v1/admin/users/{id}` | admin (`role`, `is_active`) |

```mermaid
sequenceDiagram
    Client->>API: POST /auth/login (email, password)
    API->>DB: find user, verify Argon2 hash
    API-->>Client: JWT (user id and expiry only)
    Client->>API: request with Authorization: Bearer token
    API->>API: check signature and expiry
    API->>DB: load user, role and active flag
    API-->>Client: response, or 401 / 403
```

In the API docs page, press **Authorize** and paste the `access_token`.

### First admin

Create your own admin account (the password is asked for, not passed as an argument):

```powershell
uv run --directory Backend python -m scripts.create_admin --email you@example.com --name "Your Name" --phone 01700000000
```

To promote an existing user:

```powershell
uv run --directory Backend python -m scripts.create_admin --email you@example.com --promote
```

## Venue and court APIs

All paths start with `/api/v1`. List endpoints accept `page` and `size`.

| Method | Path | Who | Filters |
|---|---|---|---|
| GET | `/venues`, `/venues/{id}` | anyone | `search`, `area` |
| POST, PATCH, DELETE | `/venues`, `/venues/{id}` | admin | |
| GET / PUT | `/venues/{id}/policy` | anyone / admin | |
| GET | `/courts`, `/courts/{id}` | anyone | `venue_id`, `sport_type`, `min_price`, `max_price`, `search` |
| POST, PATCH, DELETE | `/courts`, `/courts/{id}` | admin | |
| GET / POST | `/courts/{id}/price-rules` | anyone / admin | |
| PATCH, DELETE | `/price-rules/{id}` | admin | |
| GET | `/memberships/me` | logged in user | |
| GET, POST, PATCH, DELETE | `/memberships`, `/memberships/{id}` | admin | `user_id`, `venue_id` |
| GET | `/admin/venues`, `/admin/courts` | admin | includes inactive records |

Rules:

- `DELETE` on a venue or court deactivates it, so booking history stays.
- Prices are per slot. A court's `base_price` applies when no price rule matches.
- `close_time` earlier than `open_time` means the venue closes the next day.
- Price rules of the same court and day type cannot overlap. `end_time` `00:00` means midnight.
- Money is returned as a string such as `"1500.00"` to avoid rounding problems.

## Booking

| Method | Path | Who |
|---|---|---|
| GET | `/courts/{id}/slots?date=YYYY-MM-DD` | anyone |
| POST | `/bookings/quote` | logged in user |
| POST | `/bookings` | player for self; staff and admin may send `user_id` |
| GET | `/bookings`, `/bookings/{id}` | player sees own; staff and admin see all |
| POST | `/bookings/{id}/cancel` | owner, staff, admin |
| PATCH | `/bookings/{id}/status` | staff, admin |
| GET | `/customers` | staff, admin (to find a customer) |

Times are sent with a time zone, for example `2027-01-05T18:00:00+06:00`.

```mermaid
flowchart TD
    A[Request] --> B[Release expired holds]
    B --> C[Court active and venue has a policy]
    C --> D[Time matches slots and opening hours]
    D --> E[Price per slot minus membership discount]
    E --> F[Insert as pending]
    F -->|overlap constraint| G[HTTP 409]
    F --> H[HTTP 201]
```

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> confirmed
    pending --> cancelled
    confirmed --> completed
    confirmed --> cancelled
    confirmed --> no_show
```

- **Price:** each slot takes the matching weekday or weekend price rule, otherwise the base
  price. The membership discount is applied to the sum.
- **Double booking:** a PostgreSQL exclusion constraint rejects overlaps, even when two
  requests arrive together.
- **Hold:** a player's pending booking is released after the venue's `hold_minutes`. Until
  online payment exists, staff confirm bookings. Staff-made bookings do not expire.
- **Cancellation:** pending bookings can be cancelled before they start. Confirmed ones need
  the venue's `cancellation_window_hours`. Admin can always cancel. No refund is made yet.
- A venue without a policy cannot be booked.

## Demo data

```powershell
uv run --directory Backend python -m scripts.seed
```

This creates two **demo** venues with five courts, price rules and a policy. They are
invented examples, not real businesses or real policies. It is safe to run again.

### Demo credentials

Set `SEED_PASSWORD` (8+ characters) in `.env` and run the seed command. The accounts
below then use that password. No password is stored in the repository.

| Email | Role |
|---|---|
| `demo.admin@example.com` | admin |
| `demo.staff@example.com` | staff |
| `demo.player@example.com` | player (10% membership in the first demo venue) |

## Database

PostgreSQL 17 with the `vector` and `btree_gist` extensions. The schema is managed only
by Alembic.

| Table | Holds |
|---|---|
| `users` | accounts and roles |
| `venues`, `venue_policies` | venues and their booking rules |
| `courts`, `price_rules` | courts and peak / off-peak prices |
| `bookings` | reservations; overlaps are blocked by the database |
| `payments`, `refunds` | money transactions |
| `memberships` | discounts per venue |
| `knowledge_chunks` | text and embeddings for RAG |
| `chat_logs` | questions asked to the assistant |

After changing a model, create a migration and review the generated file:

```powershell
uv run --directory Backend alembic revision --autogenerate -m "describe the change"
```

## Environment variables

All variables are listed in [.env.example](.env.example).

- `VENUE_TIMEZONE` (default `Asia/Dhaka`) and `WEEKEND_DAYS` (default `[4,5]`, Friday and Saturday).

- Always required: `DATABASE_URL`, `JWT_SECRET_KEY` (32+ characters).
- Also required when `APP_ENV=production`: LLM, embedding, SSLCommerz, payment URL
  and `FRONTEND_URL` settings.

## Tests and checks

Integration tests need the database container. They use `TEST_DATABASE_URL`, rebuild that
database from the migrations and empty it after each test.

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
# FUTSORA-AI-Powered-Sports-Turf-Court-Booking-Management-Platform
