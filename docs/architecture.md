# FUTSORA: Architecture and Plan

This is the design we follow. When a decision changes, update this file in the same commit.

## 1. Repository inspection (before any code)

| Item | Finding |
|---|---|
| Existing files | Two empty folders: `Backend/`, `Frontend/` |
| Git | Not a repository yet, so no branch and no working tree |
| Project document and marking rubric | Not present in the folder |
| Tools | Python 3.12.10, uv 0.12, Git 2.53, Node 26, Docker CLI 29 |
| Docker daemon | Not running |
| Local PostgreSQL | 17.9 on port 5432, without the pgvector extension |

## 2. Backend architecture

```
repository root
├── Backend/            FastAPI application (pyproject.toml, uv.lock)
│   ├── app/
│   │   ├── core/           config, database, errors, logging, security
│   │   ├── integrations/   llm, payments/sslcommerz, embeddings
│   │   └── modules/        auth, users, venues, courts, bookings, ...
│   ├── alembic/
│   ├── scripts/
│   └── tests/
├── Frontend/           React + TypeScript web app (Vite, Tailwind, shadcn/ui)
├── docs/
├── docker-compose.yml  added with the database in Phase 2
├── .env.example
├── learning.md
└── progress.md
```

The existing `Backend/` and `Frontend/` folders are kept. Compose and `.env.example`
stay at the root so that `docker compose up --build` works right after cloning.

Request flow: `controller -> service -> repository -> PostgreSQL`.

- Controllers only deal with HTTP.
- Services hold business rules.
- Repositories hold queries.
- Folders are created when a module is implemented, not as empty placeholders.

## 3. Database relationships

```mermaid
erDiagram
    users ||--o{ bookings : "books"
    users ||--o{ payments : "pays"
    users ||--o{ memberships : "has"
    users ||--o{ chat_logs : "asks"
    venues ||--o{ courts : "contains"
    venues ||--o{ memberships : "offers"
    venues ||--o| venue_policies : "configures"
    courts ||--o{ price_rules : "priced by"
    courts ||--o{ bookings : "reserved in"
    bookings ||--o{ payments : "paid by"
    payments ||--o{ refunds : "refunded by"
```

`knowledge_chunks` stands alone. Two tables are added to the required nine:

- `venue_policies`: advance percentage, cancellation window, refund percentage, hold time.
- `refunds`: one row per refund attempt with the gateway reference and status.

Rules:

- Money is `NUMERIC(10,2)` in the database and `Decimal` in Python.
- Times are `timestamptz`. Venue local time is Asia/Dhaka.
- Venues, courts and users are deactivated, not deleted.
- A user cannot hold two overlapping memberships of one venue (exclusion constraint).
- Bookings and payments use `ON DELETE RESTRICT`. Price rules cascade with their court.
- Unique: `users.email`, `payments.transaction_id`, `refunds.refund_transaction_id`,
  `knowledge_chunks (source, chunk_index)`.
- Indexes on foreign keys, `bookings (court_id, start_at)` and `payments (status, paid_at)`.

## 4. Booking and double-booking prevention

The database is the final guard:

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;

ALTER TABLE bookings ADD CONSTRAINT bookings_no_overlap
EXCLUDE USING gist (
    court_id WITH =,
    tstzrange(start_at, end_at, '[)') WITH &&
) WHERE (status <> 'cancelled');
```

- `[)` lets 6:00-7:00 and 7:00-8:00 sit next to each other.
- A violation is caught, rolled back and returned as HTTP 409.
- The availability check in the service is only for a friendly message.
- Concurrent inserts can also fail with a PostgreSQL deadlock error, so Phase 5 must
  treat that as a conflict too.
- State machine: `pending -> confirmed -> completed`, `pending -> cancelled`,
  `confirmed -> cancelled`, `confirmed -> no_show`. Anything else is rejected.
- A player's unpaid `pending` booking holds the slot for the venue's `hold_minutes`,
  then it is cancelled (done on the next booking request, no background job). A payment
  that arrives after that must be flagged for refund (Phase 6).
- Opening hours and weekend are read in the venue time zone from the settings.

## 5. SSLCommerz integration

Source: <https://developer.sslcommerz.com/doc/v4/> (read on 2026-12-01).

| Purpose | Method | Path (sandbox host `sandbox.sslcommerz.com`) |
|---|---|---|
| Start session | POST | `/gwprocess/v4/api.php` |
| Validate payment | GET | `/validator/api/validationserverAPI.php` |
| Transaction query, refund, refund status | GET | `/validator/api/merchantTransIDvalidationAPI.php` |

```mermaid
sequenceDiagram
    Player->>API: create booking
    API->>DB: pending booking + pending payment
    API->>SSLCommerz: start session
    SSLCommerz-->>API: GatewayPageURL, sessionkey
    API-->>Player: checkout URL
    Player->>SSLCommerz: pays on hosted page
    SSLCommerz->>API: IPN / return callback
    API->>SSLCommerz: validate val_id
    API->>DB: lock payment row, verify, update once
```

- A callback is only a signal. Status changes after the Validation API confirms
  `VALID` or `VALIDATED` and `tran_id`, amount and currency (BDT) match our record.
- `SELECT ... FOR UPDATE` on the payment row makes repeated callbacks harmless.
- `risk_level = 1` keeps the payment in `processing` for manual review.
- Limits from the doc: amount 10 to 500000 BDT, `tran_id` at most 30 characters.
- Session start needs customer name, email, phone, city, postcode and country.
- Refunds need `bank_tran_id` and a unique `refund_transaction_id`. A refund is
  marked done only after the status query says `refunded`.
- The doc describes the refund status `cancelled` with a success sentence, which looks
  like a copy error. It is treated as unknown and left for a manual check.
- A refund request without an answer is never resent automatically.
- `bookings.advance_paid` is money applied to the booking. Refunds are recorded only in
  `refunds`, so revenue reports must subtract them.
- The doc does not describe the IPN hash algorithm, so `verify_sign` is not used; the
  Validation API is the proof. The callback method is also undocumented: the API accepts
  form POST, which still has to be confirmed in the sandbox.
- Fail and cancel messages are checked with the transaction query before they are applied.
- Customer addresses are not collected, so the venue address and area are sent.

## 6. Authentication and authorization

- Argon2 password hashing, short-lived JWT access token carrying only the user id.
- `get_current_user` loads the user and role from the database on every request.
- `require_role(...)` guards admin and staff routes. Services check ownership.
- Registration always creates a player. Only an admin changes roles.
- 401 for authentication failures, 403 for permission failures.

## 7. AI, RAG and MCP

```mermaid
flowchart LR
    Chat[POST /chat] --> ChatService --> LLM[integrations/llm]
    LLM --> Executor[Tool executor]
    MCP[MCP: HTTP and stdio] --> Services
    Executor --> Services --> Repos --> PG[(PostgreSQL + pgvector)]
    Services --> Embed[Embedding service]
```

- The LLM client is an interface, so the provider is chosen by configuration.
- Tools are read-only, run as the current user, and the loop is capped (3 to 5).
- Built tools: `find_courts`, `free_slots`, `price_quote`, `booking_status`,
  `search_knowledge` (RAG), `daily_revenue`. `find_courts` was added so the model never has
  to guess a `court_id`.
- RAG: embed the question, cosine search, keep 3 to 5 chunks above a threshold,
  answer with sources, or say the information was not found.
- Embedding model: `intfloat/multilingual-e5-small`, served by the `embedding` Compose
  service (text-embeddings-inference). The client adds the `query:` / `passage:` prefixes
  e5 needs. The vector column is 384 wide, with
  an HNSW cosine index. Another model size needs a new migration.
- MCP tools call the same services as the REST API. HTTP uses a bearer token.
- Security (Phase 13): `core/rate_limit.py` is an in-memory limiter used by the login,
  register and chat controllers; `core/security_headers.py` is a plain ASGI middleware, so
  it also covers `/mcp` and streaming. `DBAPIError` data errors become 422 in
  `exception_handlers.py`. A pending-hold cap is checked in `BookingService`.
- MCP (`app/mcp_server`) wraps the same functions as the chat tools (`booking_tools`), so
  there is one implementation of free slots, quotes and the daily report. The route is added
  to the FastAPI app as `/mcp`; mounting it would redirect `/mcp` to `/mcp/`.

## 7b. Docker (Phase 14)

- Compose runs `db`, `embedding` and `backend`. `backend` waits for both to be healthy.
- The build context is the repository root, because the image also holds `knowledge/`
  (`scripts/ingest.py` looks for `../knowledge`, so the image mirrors the repository layout
  under `/srv`).
- Compose overrides `DATABASE_URL` and `EMBEDDING_SERVICE_URL` with service names; everything
  else is read from `.env` at start time, not at build time.
- The entrypoint runs migrations, then `exec`s uvicorn (single worker: the rate limiter is
  in memory).

## 8. Roadmap

| Phase | Content |
|---|---|
| 0 | Repository inspection |
| 1 | Backend foundation |
| 2 | Database design and migrations |
| 3 | Authentication and authorization |
| 4 | Venues, courts, pricing |
| 5 | Booking engine and availability |
| 6 | SSLCommerz payments |
| 7 | Refunds and reconciliation |
| 8 | Admin and reporting APIs |
| 9 | LLM chat |
| 10 | Tool calling |
| 11 | RAG |
| 12 | MCP server |
| 13 | Testing and security audit |
| 14 | Docker and deployment |
| 15 | Frontend |

Tests are written inside each phase. Phase 13 fills gaps and audits security.

## 9. Risks and dependencies

| Risk | Effect | Plan |
|---|---|---|
| No SSLCommerz sandbox account yet | Phase 6 cannot be verified end to end | Register a sandbox store |
| IPN cannot reach localhost | IPN untested locally | Use a public tunnel or a deployed server |
| Refund API needs a registered public IP (stated for live) | Live refunds may fail | Confirm with SSLCommerz |
| SSLCommerz doc is old and has contradictions | Wrong assumptions | Verify each step in the sandbox |
| No LLM API key yet | Phase 9 blocked | Choose a provider |

## 10. Decisions taken as assumptions (Phase 4)

- A price is per slot.
- `close_time` earlier than `open_time` means the next day. A price rule cannot cross
  midnight, so it is split into two rules.
- Venue, court and price lists are public. Changes are admin only.

## 11. Report definitions (Phase 8)

- Revenue follows the money: received on `paid_at`, returned when the refund is confirmed.
- Occupancy counts business days, so a slot after midnight belongs to the previous day.
- The AI tools and MCP will call `ReportService`, not their own queries.

## 12. Open decisions

| Question | Working assumption |
|---|---|
| Is there a longer project document besides the rubric? | Follow the written instructions |
| Which days are weekend? | Friday and Saturday, configurable |
| LLM provider? | Decide before Phase 9 |

Multi-tenant SaaS later: add a `businesses` table above `venues` and a `venue_staff`
table. Nothing in the current design blocks this.

Business facts in this project are assumptions. No venue owner has been interviewed,
and demo policies are not real venue policies.
