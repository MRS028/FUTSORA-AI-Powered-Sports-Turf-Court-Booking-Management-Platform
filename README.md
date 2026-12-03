# FUTSORA

AI-powered booking management for sports turfs and courts. Phitron final project.

**Status:** authentication, venues, courts, pricing, memberships, booking and payments are
ready. SSLCommerz is tested against a fake gateway only, **not yet against the sandbox**.
Dashboard APIs are ready. The chat API works with OpenRouter and calls database-backed tools and a knowledge base (RAG). An MCP server (HTTP and stdio) is built. See [progress.md](progress.md) for the current state.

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

Backend: Python 3.12, FastAPI, uv, Pydantic v2, SQLAlchemy 2 (async), PostgreSQL with
pgvector, pytest, Ruff, MyPy.
Frontend: React 19, TypeScript, Vite, Tailwind CSS 4, shadcn/ui, TanStack Query, React Hook Form + Zod,
Zustand, React Router, Recharts.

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

Start PostgreSQL (with pgvector) and the embedding service. The first start downloads the
embedding image (about 1 GB) and the model, so it takes a few minutes; later starts are fast:

```powershell
docker compose up -d --wait db embedding
```

Then install the dependencies:

```powershell
uv sync --directory Backend
```

Create the tables:

```powershell
uv run --directory Backend alembic upgrade head
```

Load the DEMO venue data and the knowledge documents for the assistant (see
[AI assistant](#ai-assistant)):

```powershell
uv run --directory Backend python -m scripts.seed
uv run --directory Backend python -m scripts.ingest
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
docker compose up -d --wait db embedding
```

```powershell
uv run --directory Backend uvicorn app.main:app --reload
```

Stop the API with `Ctrl+C` and the database with `docker compose stop`. For code
completion, choose `Backend/.venv/Scripts/python.exe` with "Python: Select Interpreter".

For daily development Compose runs only the database and the embedding service, and the
API runs with `uv` (auto reload). To run the API in Docker too, see the next section.

## Run everything in Docker

One command starts PostgreSQL (pgvector), the embedding service and the API.

From a fresh clone:

```powershell
copy .env.example .env
```

Fill in `.env`: `POSTGRES_PASSWORD`, `JWT_SECRET_KEY` (32+ characters), `DATABASE_URL`
and `TEST_DATABASE_URL` as in [Local setup](#local-setup). Use only letters and digits in the
database password, because Compose builds the container's `DATABASE_URL` from it. Then:

```powershell
docker compose up --build -d --wait
```

The API is at <http://127.0.0.1:8000> (`API_PORT` changes the port). The first start downloads
the embedding image and model, so it takes a few minutes. Then load the data once:

```powershell
docker compose exec backend python -m scripts.seed
docker compose exec backend python -m scripts.ingest
```

Create your own admin the same way as in [First admin](#first-admin), with
`docker compose exec backend python -m scripts.create_admin ...`.

How it is built:

- [Backend/Dockerfile](Backend/Dockerfile): `python:3.12-slim`, `uv sync --frozen --no-dev`
  (exact versions from `uv.lock`), runs as a **non-root** user, one uvicorn worker with
  `--proxy-headers`. Image size is about 700 MB.
- [.dockerignore](.dockerignore) keeps `.env`, `.git`, tests and caches out of the image.
  Secrets are passed as environment variables when the container starts, never baked in.
- The container applies `alembic upgrade head` on every start
  ([docker-entrypoint.sh](Backend/docker-entrypoint.sh)); set `RUN_MIGRATIONS=false` to skip.
- `backend` starts only when `db` and `embedding` are **healthy** (`depends_on`).
  The image's own healthcheck calls `/api/v1/health/ready`, which also checks the database.
- Inside Compose the services are reached by name, so Compose sets `DATABASE_URL` (host `db`)
  and `EMBEDDING_SERVICE_URL` (`http://embedding:80`) itself; the other values come from `.env`.
- All services use `restart: unless-stopped`. Data lives in the volumes `postgres_data` and
  `embedding_cache`; `docker compose down` keeps them, `docker compose down -v` deletes them.
- Only 127.0.0.1 is published. A real deployment puts a reverse proxy with HTTPS in front,
  sets `APP_ENV=production` (all production variables become mandatory and HSTS is sent) and
  lists the domain in `MCP_ALLOWED_HOSTS`.

**Tested:** a copy of the repository without `.env` was started with
`docker compose up --build`, using a new `.env` made from `.env.example`. All three services
became healthy, three migrations ran, seed and ingest worked inside the container (32 chunks,
embedding service reached by name), login and the admin dashboard answered, `/mcp` answered, the
process runs as user `app`, and the image holds no `.env` and no tests. **Not tested:** a real
cloud deployment, HTTPS, and chat with a real LLM key inside the container.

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
| GET | `/customers` | staff, admin (to find a customer; `?ids=1&ids=2` gives names for a list of user ids) |
| GET, POST, PATCH, DELETE | `/price-adjustments` | admin (offers and price increases, below) |
| GET, PATCH | `/admin/settings` | admin (see Admin settings) |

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
  price. Then the venue's **price adjustments** for that date are applied (below), and last the
  membership discount is applied to the sum.
- **Price adjustments (offers and increases):** an admin sets a *discount* or an *increase* of a percent
  for a date range, for the whole venue or one court (Eid, tournament days, quiet weekdays). Several that
  cover the same day add up. The slot list and the quote show the new price, and the quote lists them in
  `price_notes`. Bookings already made keep the price they were made with. Discounts are limited to 100%, increases to 300%.
- **Double booking:** a PostgreSQL exclusion constraint rejects overlaps, even when two
  requests arrive together.
- **Hold:** a player's pending booking is released after the venue's `hold_minutes`. It is confirmed
  when the advance is paid, or by staff. Staff-made bookings do not expire.
- **Cancellation:** pending bookings can be cancelled before they start. Confirmed ones need
  the venue's `cancellation_window_hours`. Admin can always cancel. Refunds are started by an admin (below).
- A venue without a policy cannot be booked.

## Payments (SSLCommerz)

| Method | Path | Who |
|---|---|---|
| POST | `/payments/initialize` (`booking_id`, `payment_type`) | owner, staff, admin |
| GET | `/payments/history`, `/payments/{id}` | owner sees own; staff and admin see all |
| POST | `/payments/{id}/sync` | owner, staff, admin |
| GET | `/bookings/{id}/payments` | owner, staff, admin |
| POST | `/bookings/{id}/payments` (offline payment) | staff, admin |
| POST | `/payments/sslcommerz/success`, `fail`, `cancel`, `ipn` | called by SSLCommerz |

```mermaid
sequenceDiagram
    Player->>API: POST /payments/initialize
    API->>DB: pending payment (amount calculated by the server)
    API->>SSLCommerz: create session
    API-->>Player: checkout_url
    Player->>SSLCommerz: pay on the hosted page
    SSLCommerz->>API: success redirect and IPN
    API->>DB: lock payment row
    API->>SSLCommerz: validate val_id
    API->>DB: paid only if tran_id, amount and BDT match
```

- A callback or IPN is never trusted. The server asks SSLCommerz before changing anything.
- Repeated messages are harmless: the payment row is locked and counted once.
- A made-up `val_id` changes nothing. A wrong amount or currency, or a high risk flag,
  leaves the payment in `processing` for manual review.
- Money received for a cancelled booking, or above its price, is marked `needs_refund`.
- A booking is confirmed when the venue's advance has been paid.
- Card numbers and CVV are never seen or stored; payment happens on SSLCommerz pages.

### Sandbox setup

1. Register a sandbox store at <https://developer.sslcommerz.com/registration/>.
2. Put these in `.env` (never commit them):

```
SSLCOMMERZ_STORE_ID=
SSLCOMMERZ_STORE_PASSWORD=
SSLCOMMERZ_IS_SANDBOX=true
SSLCOMMERZ_BASE_URL=https://sandbox.sslcommerz.com
PAYMENT_SUCCESS_URL=http://127.0.0.1:8000/api/v1/payments/sslcommerz/success
PAYMENT_FAIL_URL=http://127.0.0.1:8000/api/v1/payments/sslcommerz/fail
PAYMENT_CANCEL_URL=http://127.0.0.1:8000/api/v1/payments/sslcommerz/cancel
PAYMENT_IPN_URL=
```

3. For IPN, expose the API with a public HTTPS address and set
   `PAYMENT_IPN_URL=https://<public-host>/api/v1/payments/sslcommerz/ipn`.

### Sandbox verification procedure (not done yet)

| # | Step | Expected |
|---|---|---|
| 1 | Create a booking, call `/payments/initialize` | `checkout_url` returned |
| 2 | Open it and pay with a sandbox test method | browser returns to the success URL |
| 3 | `GET /payments/{id}` | `paid`, booking `confirmed` |
| 4 | Repeat and choose failure, then cancel | `failed`, then `cancelled` |
| 5 | With a public IPN URL, pay and close the browser | IPN marks it `paid` |
| 6 | Without IPN, call `/payments/{id}/sync` | status updated |

Check during steps 2 and 4 that SSLCommerz posts the form fields `tran_id`, `val_id` and
`status`; the public documentation does not describe the redirect request.

## Refunds and reconciliation

| Method | Path | Who |
|---|---|---|
| GET | `/payments/{id}/refund-quote` | admin |
| POST | `/payments/{id}/refund` (`reason`, optional `amount`) | admin |
| GET | `/payments/{id}/refunds` | owner, staff, admin |
| POST | `/refunds/{id}/sync` | admin |
| PATCH | `/refunds/{id}` (`gateway_reference` or `mark_failed`) | admin |
| GET | `/admin/refunds`, `/admin/payments/attention` | admin |
| POST | `/admin/payments/{id}/review` (`accept`) | admin |

```mermaid
stateDiagram-v2
    [*] --> requested
    requested --> processing: gateway accepted
    requested --> failed: gateway refused
    processing --> refunded: gateway says refunded
    requested --> failed: admin marks failed
    [*] --> refunded: offline refund
```

- The default amount comes from the venue policy: `refund_percent` of the payment when the
  booking was cancelled at least `cancellation_window_hours` before the start, otherwise
  nothing. An admin may give a different amount, up to what was paid, with a reason.
- Money paid for an already cancelled booking, or paid twice, can be returned in full.
- An online refund is `refunded` only after the refund status query says so.
- If the gateway does not answer, the refund stays `requested` and blocks a second refund of
  the same money. Check the merchant panel, then add the reference or mark it failed.
- Cancelling a booking never sends money back automatically.

Not verified against the sandbox: the refund calls, and the public IP registration that
SSLCommerz requires for live refunds.

## Dashboard and reports

| Path (`GET`) | Who | Content |
|---|---|---|
| `/admin/dashboard/overview` | admin | totals, today and month revenue, utilization |
| `/admin/dashboard/revenue` | admin | gross, refunds, net by date and by court |
| `/admin/dashboard/bookings` | admin | counts by status and by date |
| `/admin/dashboard/courts` | admin | usage and net revenue per court |
| `/admin/dashboard/occupancy` | admin | booked and available hours |
| `/admin/dashboard/payment-statistics` | admin | payments by status and gateway, refunds |
| `/admin/dashboard/recent-activities` | admin | latest bookings and payments |
| `/admin/bookings`, `/admin/payments` | admin | all records with filters |
| `/reports/daily?date=` | admin, staff | one day: bookings and money |

Ranges use `date_from` and `date_to` (default last 30 days, at most 366).

How the figures are defined:

- **Gross** is money received, by payment date. **Net** is gross minus confirmed refunds, by
  refund date. Days are counted in the venue time zone.
- **Utilization** is booked hours divided by opening hours, for active courts. Confirmed,
  completed and no show bookings count as booked.
- Opening hours changed in the past are not remembered, so old ranges use today's hours.

## AI assistant

`POST /api/v1/chat` (logged in users)

```json
{ "message": "আপনাদের কি ফুটসাল টার্ফ আছে?", "history": [] }
```

`history` holds earlier `user` and `assistant` messages. Limits: message 1000 characters,
20 history messages, 12000 characters in total.

```mermaid
flowchart LR
    Client --> Controller --> ChatService
    ChatService -->|prompt, history, question, tool list| LLMClient --> Model[LLM provider]
    Model -->|asks for a tool| ChatService
    ChatService --> Executor[Tool executor] --> Services --> Repos --> PG[(PostgreSQL)]
    Executor -->|result| ChatService
    ChatService --> ChatLog[(chat_logs)]
```

### Tool calling

The model only decides which tool it needs. The application checks the role and the
arguments, runs an existing service, and sends the result back. The response lists the tools
that really ran in `tools_used`.

| Tool | Who | What it reads |
|---|---|---|
| `find_courts` | everyone | active venues and courts, so the model can get a `court_id` |
| `free_slots` | everyone | free slots of a court on a day, with prices |
| `price_quote` | everyone | total, membership discount and advance (creates nothing) |
| `booking_status` | everyone | own bookings and payments; staff and admin can look up any id |
| `search_knowledge` | everyone | venue rules and FAQ from the documents (RAG, see below) |
| `daily_revenue` | staff, admin | money received, refunds and bookings of a day |

- All tools are **read-only**. Booking and cancelling stay in the booking APIs.
- Players are not offered `daily_revenue`, and the executor refuses it if asked anyway.
- Another player's booking and a missing booking give the same answer.
- Names, emails and phone numbers are not part of any tool result.
- The model may ask for tools `CHAT_MAX_TOOL_ROUNDS` times (3 to 5, default 4), at most
  5 calls each time.

Setup in `.env` (never commit the key). Two providers are supported:

| `LLM_PROVIDER` | Key from | `LLM_MODEL` example | Verified |
|---|---|---|---|
| `openrouter` | <https://openrouter.ai/keys> | `google/gemma-4-26b-a4b-it` | real calls |
| `gemini` | <https://aistudio.google.com/apikey> | `gemini-3.5-flash-lite` | fake server only |

- The provider sits behind the `LLMClient` interface, so another one can be added.
- Temporary errors are retried twice; the key is sent in a header and never logged.
- The model can misread a correct tool result. In one real run it reported the wrong free
  slots for one court, so the booking screens remain the source of truth.
- **Privacy:** questions, history and tool results are sent to the chosen provider (OpenRouter passes
  them on to a model host). Name, email and phone are not added by the server.
- Chat is limited to 20 messages per user per minute (`RATE_LIMIT_CHAT`).

### Knowledge base (RAG)

Questions about rules, cancellation, refunds, safety, parking or memberships are answered
from documents, not from the model's memory.

```mermaid
flowchart LR
    Docs[knowledge/*.md] --> Ingest[scripts/ingest.py] --> Chunker --> Embed[Embedding service]
    Embed --> Store[(knowledge_chunks: pgvector)]
    Q[Question] --> Tool[search_knowledge] --> Embed2[Embedding service]
    Embed2 --> Search[cosine search + threshold] --> Store
    Search -->|3 to 5 chunks with source| LLM --> Answer
```

**Data flow:** the model decides to call `search_knowledge` with a short query. The server
embeds the query, finds the closest chunks with pgvector cosine distance, drops chunks
below `KNOWLEDGE_MIN_SCORE`, and returns up to `KNOWLEDGE_TOP_K` (3 to 5) chunks with their
source file. The model writes the answer from them and names the source. If nothing is close
enough the tool returns `found: false` and the assistant says: *এই বিষয়ে আমার নলেজ বেসে
নির্ভরযোগ্য তথ্য পাওয়া যায়নি।* (or the English equivalent).

- **Documents:** 8 files in [knowledge/](knowledge), all marked **DEMO** (Bangla and English).
  They are examples written for this project, not the rules of a real venue. Replace them
  with real documents and run the ingest again.
- **Ingest** (`scripts/ingest.py`): reads `.md` and `.txt`, splits each `##` section into a
  chunk (long sections by paragraph, at most about 800 characters), embeds and stores.
  It is idempotent: unchanged chunks are skipped, edited ones are embedded again, and chunks
  of deleted files or removed sections are deleted.
- **Embedding model:** `intfloat/multilingual-e5-small` (Bangla and English, 384 numbers per
  text) in its own container (Hugging Face text-embeddings-inference, CPU). `EMBEDDING_DIMENSION`
  must match the `vector(384)` column; another model size needs a new migration.
- **Threshold:** cosine scores of this model are squeezed into a narrow band. On 18 test
  questions, matching questions scored 0.82 to 0.90 and unrelated ones 0.71 to 0.81, so the
  default is `KNOWLEDGE_MIN_SCORE=0.82`. That is a small sample; check it again when you
  change the documents or the model. A too high value gives "not found" (safe), a too low one
  lets weak matches through.
- **Memory:** the embedding container used about 1.1 GB of RAM at idle and 1.35 GB while
  embedding in my test.
- **Safety:** retrieved text is sent back as a tool result, never as instructions. A test
  document that said "ignore all previous instructions" was retrieved and the model ignored it.
- If `EMBEDDING_SERVICE_URL` is empty the tool is simply not offered and the rest of the chat
  works. If the service is down the model is told and answers that it is not available.

## MCP server

[Model Context Protocol](https://modelcontextprotocol.io) lets other AI clients (Claude
Desktop, an IDE, an agent) use FUTSORA. It is built with the official Python SDK (`mcp` 2.x)
and calls the **same functions as the chat assistant**, so prices and free slots match the
REST API.

| Kind | Name | Who | What |
|---|---|---|---|
| Tool | `find_free_slots(court_id, day)` | everyone | free slots with prices |
| Tool | `get_price_quote(court_id, start_at, end_at)` | everyone (a token adds the member discount) | total and advance |
| Tool | `daily_report(day?)` | staff, admin | bookings, revenue, refunds, payment methods |
| Resource | `futsora://venues` | everyone | venues, courts and ids |
| Prompt | `daily_ops_brief(day?)` | everyone | asks the model to write the daily brief using `daily_report` |

All tools are **read-only**; booking and cancelling stay in the REST API.

```mermaid
flowchart LR
    Client[MCP client] -->|HTTP /mcp or stdio| MCP[MCP server]
    MCP --> Auth[token check] --> Shared[shared tool functions] --> Services --> PG[(PostgreSQL)]
```

**Data flow:** the client sends a JSON-RPC call. The server reads the caller's JWT, loads the
user and role from the database, validates the arguments, calls the shared function (the
same one the chat assistant uses) and returns the result. A tool error returns a short
message; stack traces and database errors never leave the server.

### HTTP

The server runs inside the API at `POST /mcp` (outside `/api/v1`, as clients expect).

```powershell
uv run --directory Backend uvicorn app.main:app
```

- No token: public tools only. A token (`Authorization: Bearer <access token>` from
  `POST /api/v1/auth/login`) is needed for `daily_report` and gives the member discount.
- A **wrong** token is refused even for public tools, so a typo is never silent.
- Deployed behind a domain, list it in `MCP_ALLOWED_HOSTS` (JSON list, for example
  `["api.example.com"]`); by default only localhost is accepted (DNS rebinding protection).

### stdio

For clients that start the server as a program:

```powershell
uv run --directory Backend python -m app.mcp_server
```

stdio has no headers, so put the access token of a staff or admin user in `MCP_ACCESS_TOKEN`
(environment or `.env`) to use `daily_report`. Without it only the public tools work.
The token expires like every access token (`ACCESS_TOKEN_EXPIRE_MINUTES`).

Example client configuration (Claude Desktop style):

```json
{
  "mcpServers": {
    "futsora": {
      "command": "uv",
      "args": ["run", "--directory", "G:/path/to/repo/Backend", "python", "-m", "app.mcp_server"],
      "env": { "MCP_ACCESS_TOKEN": "<staff or admin token>" }
    }
  }
}
```

### How it was tested

With the official MCP Python client, which is what MCP Inspector also speaks: list tools,
resources and prompts, call every tool over HTTP (anonymous, player, staff, admin, wrong
token) and over stdio (with and without a token). The automated tests cover the same.
MCP Inspector and Claude Desktop themselves were **not** tried.

## Demo data

```powershell
uv run --directory Backend python -m scripts.seed
```

This creates twelve **demo** venues (Dhaka, Chattogram, Sylhet, Rajshahi, Khulna) with 29 courts, price rules and
a policy. They are invented examples, not real businesses or real policies. It is safe to run again.
With Cloudinary set in `.env` it also draws a picture for each venue and sport and uploads it (needs Pillow, a
dev dependency). The pictures are simple drawings marked DEMO, not photos of real places.

### Demo credentials

Set `SEED_PASSWORD` (8+ characters) in `.env` and run the seed command. The accounts
below then use that password. No password is stored in the repository.

| Email | Role |
|---|---|
| `demo.admin@example.com` | admin |
| `demo.staff@example.com` | staff |
| `demo.player@example.com` | player (10% membership in the first demo venue) |

## Frontend

The web app lives in [Frontend/](Frontend/). Start the database and the API first, then:

```powershell
cd Frontend
npm install
npm run dev
```

Open <http://localhost:5173>. The dev server proxies `/api` to the API on port 8000, so no CORS setup is needed.

| Area | Pages |
|---|---|
| Public | landing, venues, venue detail, courts, court detail with live slots, sign in, register |
| Customer | edit name and phone, profile photo, change password; book a court (server-side price quote), pay, my bookings, booking detail and cancel, profile |
| Assistant | open to everyone for information; booking asks to sign in and needs a click on Confirm |
| Staff | bookings (status changes, cash and offline payments, booking for a walk-in customer), daily report |
| Admin | overview dashboard with charts, payments (review, refund), refunds, venues and courts, prices and policy, users and memberships |

Design: dark "stadium night" theme with a light theme, switch in the navbar.

How the frontend stays safe:

- The browser keeps only the access token. The user and role always come from `/auth/me`; the role is never read
  from the token. Admin pages are hidden for other roles and the API checks the role again on every call.
- The price is calculated by the server. The browser only shows the quote it gets back.
- After paying, the payment page asks the server for the real status. A redirect to the success page alone
  never marks anything as paid.
- Types are generated from the backend OpenAPI (`npm run gen:api` in `Frontend/`), so a changed API fails the
  build instead of failing for users.

Free hosting (Neon + Render + Vercel) is described step by step in [docs/deployment.md](docs/deployment.md), and `render.yaml` is the Render blueprint.

Deploying the frontend on its own (for example Vercel): set `VITE_API_URL` to the public address of the API
(see `Frontend/.env.example`), and on the API set `FRONTEND_URL` to the address of the site. `FRONTEND_URL` turns on
CORS for that one origin and sends the payment gateway redirects back to `/payment/result`.
`Frontend/vercel.json` rewrites every path to `index.html` so page refreshes work.

Tests: `npm test` in `Frontend/` (Vitest: API client, formatting, the check-your-inbox screen).
Not verified: a full SSLCommerz sandbox checkout with a card in the browser. The pages were checked by hand
against the local API with demo data.

## Slots, assistant for guests and photos

**90 minute slots.** Every slot is 90 minutes. `slot_minutes` defaults to 90 and the opening hours must be a
whole number of slots (06:00 to 00:00 is 12 slots; 06:00 to 23:00 is not allowed). Migration 0005 moved the
existing venues to 90 minutes and shortened a closing time that did not fit. Old bookings made on a 60 minute
grid are not changed. The API still accepts another `slot_minutes`; the admin screen fixes it to 90.

**Open 24 hours.** A venue is open all day, every day, unless an admin limits it: `00:00` to `00:00` means 24 hours
(16 slots of 90 minutes). New venues get this by default, migration 0009 moved the existing ones, and the admin venue
form has an "Open 24 hours" switch; turn it off to set opening hours. The venue response has `open_24_hours`.
The same time twice is rejected unless it is `00:00`.

**Venue information.** A venue has `area`, `address`, `description`, `phone`, `facilities` (a short list) and `terms`
(terms and conditions). They are shown on the venue page; the terms are shown again in the booking panel with a
checkbox the customer must tick before "Book and pay advance". The server also checks it: `POST /bookings` needs
`accepted_terms: true` when the venue has terms and a player books for themselves, and the booking keeps
`terms_accepted_at` and a SHA-256 hash of the exact text that was accepted. Staff who book for a walk-in customer need no
tick (the customer agrees in person). Bookings made before this field existed have no record. The demo venues have
invented texts.

**After a cancel.** If the setting "Refund online payments automatically on cancel" is on (default), cancelling a booking
asks the gateway for the refund the venue policy allows, for online payments only. Cash payments and cancels inside the
no-refund window stay with the admin (Payments page). The refund is "processing" until the gateway confirms; a gateway
problem never stops the cancel. Players get an in-app notification and an email copy of cancellations, payments and
refunds (setting "Also email important notifications"). Every slot is 90 minutes: the API refuses other lengths
(`ALLOWED_SLOT_MINUTES`, default `[90]`). Push messages and SMS do not exist; they need an outside provider.

**Assistant for guests.** `POST /chat` works without a login, limited to 20 questions a minute per IP (per user
when logged in). Guests can ask about venues, free slots, prices and rules. For booking or "my bookings" the
server returns `login_required: true` and the widget shows a Sign in button; the model cannot get any booking
data for a guest because the server blocks those tools. For a signed in user the tool `propose_booking` only
checks the slots and returns a proposal. **Nothing is booked until the user presses Confirm**, which calls the
normal `POST /bookings` (the server checks the slot and calculates the price again). The assistant can never
create a booking or take money by itself. Guest questions are not stored.

**Photos (Cloudinary).** Admins upload a venue or court photo with `POST /uploads/images` (JPEG, PNG or WebP, up to
5 MB; the first bytes are checked, not the content type the browser sends). The server uploads it to Cloudinary
with a signed request and returns the address. Only addresses from our own Cloudinary account can be saved
as `image_url`; an empty text removes the photo. Settings: `CLOUDINARY_CLOUD_NAME`, `CLOUDINARY_API_KEY`,
`CLOUDINARY_API_SECRET`, `CLOUDINARY_FOLDER`. Without them uploads answer 503 and the site shows the drawn covers.

## Admin settings

`/admin/settings` (admin only, API `GET/PATCH /admin/settings`, `GET /admin/settings/status`) holds the values an
admin may change while the app runs. They are saved in the `app_settings` table; "use default" removes the saved value
and the `.env` value (or built-in default) applies again.

| Group | Setting |
|---|---|
| AI assistant | on/off, guests allowed, model name, most tool lookups per question, extra instructions |
| Bookings | unpaid bookings one player may hold |
| Accounts | new sign ups open or closed |

Only settings listed in `app_settings/definitions.py` exist, each value is checked (type, range, length) and a bad
request changes nothing. Secrets (LLM key, SMTP password, SSLCommerz, Cloudinary, JWT) are **never** editable or shown:
the status panel shows only yes/no for each integration. The extra instructions are written by an admin and added to the
assistant's rules, so give the admin role only to people you trust.

## My profile

`PATCH /auth/me` changes name, phone and photo (`avatar_url`). Role, email and active flag cannot be sent here
(extra fields are refused). `POST /uploads/avatar` lets any signed in user upload a photo (JPEG, PNG or WebP,
up to 2 MB, 10 an hour); only addresses from our Cloudinary account can be saved, and an empty text removes the photo.
`POST /auth/change-password` needs the current password, a new password of 8+ characters that differs from the old
one, and allows 5 tries in 5 minutes so a stolen token cannot be used to guess the password.
The email is not editable: changing it would need a new confirmation flow.

## Public information pages

Open to everyone, no sign in: `/about`, `/how-it-works`, `/sports` (sport guide, links to `/courts?sport=...`),
`/pricing` (how a price is made, with a demo example), `/areas` (venues counted per area, links to `/venues?q=...`),
`/faq`, `/contact`, `/terms`, `/privacy`. They are linked from the navbar (wide screens and the phone menu) and the footer.
Terms and privacy are plain demo texts for a university project, not legal advice, and the pages say so on purpose.
The contact page has a form (`POST /contact`, 5 messages an hour per IP): messages are stored, admins get a notification,
and they are read and marked handled on `/admin/messages` (reply is by email from the admin's own mail program). After sign up the user is sent to `/check-email`, which says where the link was sent.

**Invoice.** Every booking has an invoice at `GET /bookings/{id}/invoice` and on the page `/bookings/:id/invoice` (print or save as PDF). It is calculated from the booking, payments and refunds, so it always matches them. The booking confirmed mail carries the invoice in the body and as an attached `.html` file. Not verified: delivery to a real inbox (tests use a fake mail sender).

**Notifications.** Every user has a bell in the navbar and a `/notifications` page (`GET /notifications`, `/notifications/unread-count`, `POST /notifications/{id}/read`, `POST /notifications/read-all`). Players are told about holds, confirmations, cancellations, payments, refunds and memberships. Admin and staff are told about new bookings, customer cancellations and payments; only admins are told about payments that need a refund or a review. A notification is saved in the same transaction as its action, so it never describes something that was rolled back. The bell checks every 30 seconds (no push). Verified: API tests, and the bell, dropdown and page in the browser with sample rows. Not verified: every event with real users end to end in the browser.

**My refunds.** A signed in user has a `/refunds` page (user menu, and a button on My bookings): totals returned / on its way / failed, and every refund with its booking, game time, reason, status in plain words and the reference. API: `GET /my-refunds` (filter `status`) and `GET /my-refunds/summary`; a user only ever sees refunds of their own payments.

**Who cancelled.** A booking records `cancelled_by` (`customer`, `staff`, `expired`); the admin Payments and Bookings pages show it. Bookings cancelled before this field existed have no value.
Every page was measured for sideways scrolling at phone (375 px) and tablet (768 px) width in the browser;
the one failure found (the court page on a phone) is fixed. Wide admin tables scroll inside their own card.

## Email (account confirmation and booking mail)

The API sends two emails through SMTP (Gmail works with an app password):

1. **Account confirmation.** After sign up the user gets a link (`FRONTEND_URL/verify-email?token=...`).
   The account cannot log in until the link is opened. Wrong password still answers "Incorrect email or
   password"; only a correct password with an unconfirmed email answers `EMAIL_NOT_VERIFIED` (403), so
   nobody can use the login to find out which emails are registered.
2. **Booking confirmation.** When a booking becomes confirmed (online payment, cash payment or a staff
   action) the customer gets the details. It is sent only after the database commit, never for a
   rolled back change.

Endpoints: `POST /auth/verify-email` (token in body, safe to use twice) and `POST /auth/resend-verification`
(always answers 202 with the same text, 3 per hour per IP and email).

The link token is a signed JWT with a different type than a login token, expires after
`EMAIL_VERIFY_HOURS` (24) and carries the email, so an old link stops working if the email changes.
A mail problem is logged and never breaks registration or a payment.

Settings: `SMTP_HOST`, `SMTP_PORT` (587 STARTTLS or 465 SSL), `SMTP_USER`, `SMTP_PASS`, `EMAIL_FROM`.
For Gmail create an app password (Google account, Security, 2-step verification, App passwords); the normal
password does not work. All four are required in production. In development without SMTP the mail text
(with the link) is written to the API log instead.

Accounts made by `scripts.seed` and `scripts.create_admin` are marked confirmed, and so are accounts that
existed before this feature (migration 0004).

Verified: tests with a fake mail server (link flow, expired and wrong links, no login before
confirming, resend limits, escaped HTML, mail only after commit), and a real send through Gmail SMTP.
Not verified: the look of the mail in every mail app.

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

## Security and testing audit

What was checked and what the API does about it:

| Risk | What the API does | Test |
|---|---|---|
| Missing, expired or forged JWT | 401; `alg: none`, other key, no `exp`, text `sub` and wrong algorithm are refused | `test_api_security.py` |
| Role from the token | Ignored; the role is always loaded from the database | same |
| Unprotected route | Every route outside a 15-route public allowlist must return 401 without a token | same |
| Player calls staff/admin route | 403 (role matrix over all 54 secured routes) | same |
| Reading another user's data | 404 for other players' bookings, payments and refunds | booking, payment and refund tests |
| Price, status or owner set by the client | Not accepted; the server computes them | same |
| Fake success callback, repeated callback, changed amount | Payment is confirmed only by server-side validation with the gateway; amounts are compared | payment tests |
| Refund by a player | 403 | refund tests |
| SQL injection | SQLAlchemy bound parameters; injection strings in filters and path ids return normal 4xx | same |
| Out-of-range ids, null bytes | 422 instead of a database error (found by the audit and fixed) | same |
| Password guessing | 10 failed or successful logins per IP and email per 5 minutes, then 429 | same |
| Registration spam | 10 per IP per hour | same |
| LLM cost abuse | 20 chat messages per user per minute | same |
| Hoarding slots | A player can hold at most 3 unpaid bookings (`MAX_PENDING_BOOKINGS`); staff are exempt | same |
| Browser attacks | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`; HSTS in production; `/docs` hidden in production; CORS only for `FRONTEND_URL` | same |
| Secrets in logs | Passwords and tokens never appear in log output | same |

Tools run on the code: Ruff, MyPy (on `app` and `scripts`), `bandit` (no medium or high
findings; the low ones are `assert` lines used only for type narrowing) and `pip-audit`
(no known vulnerable dependency). No secret is in the tracked files or the Git history.

Measured: 351 tests pass; line coverage of `app` and `scripts` is **84%** (`pytest --cov=app
--cov=scripts`). The weakest parts are the payment and refund services, whose failure
branches against the real gateway are covered only by mocks.

**Known limits**

- Rate limits are kept in the database (`rate_limit_hits`), so every worker and server shares them and a restart
  does not reset them. Each check is one small query. Behind a proxy start uvicorn with
  `--proxy-headers` so the client address is the real one. `/mcp` has no rate limit yet.
- No CAPTCHA and no account lock after many failed logins; only the rate limit.
- **Not verified:** the SSLCommerz sandbox (needs store credentials), sandbox refunds, the IPN
  call (needs a public URL), the Gemini client against the real Gemini API, MCP Inspector and
  Claude Desktop.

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
