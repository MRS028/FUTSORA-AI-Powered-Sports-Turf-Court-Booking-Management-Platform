# Progress Tracker

| Phase | Work | Status |
|---|---|---|
| 0 | Repository inspection and plan | Done |
| 1 | Backend foundation | Done |
| 2 | Database design and migrations | Done |
| 3 | Authentication and authorization | Done |
| 4 | Venues, courts, pricing | Done |
| 5 | Booking engine and availability | Next |
| 6 | SSLCommerz payments | Not started |
| 7 | Refunds and reconciliation | Not started |
| 8 | Admin and reporting APIs | Not started |
| 9 | LLM chat | Not started |
| 10 | Tool calling | Not started |
| 11 | RAG | Not started |
| 12 | MCP server | Not started |
| 13 | Testing and security audit | Not started |
| 14 | Docker and deployment | Not started |
| 15 | Frontend and admin dashboard | Not started |

## Marking rubric

| # | Criterion | Marks | Built in | Status |
|---|---|---|---|---|
| A | Project idea and originality | 10 | whole project | Ongoing |
| B1 | Setup: uv, `/api/v1`, pydantic-settings, `.env.example`, fail on missing secret | 3 | Phase 1 | Done |
| B2 | Structure: modules, layers, `Depends` | 4 | Phase 1, 3+ | Partial: users, auth, venues, courts, memberships follow it |
| B3 | Database: async SQLAlchemy, Postgres, 3+ tables, Alembic, seed | 5 | Phase 2, 4 | Done |
| B4 | Domain API: full CRUD, schemas, filter and search | 4 | Phase 4, 5 | Partial: venues, courts, price rules, memberships done; bookings pending |
| B5 | Error handling and status codes | 3 | Phase 1 onwards | Partial: used by all current APIs |
| B6 | LLM chat: integration layer, system prompt, multi-turn | 6 | Phase 9 | Not started |
| B7 | Tool calling: 2+ database-backed tools | 7 | Phase 10 | Not started |
| B8 | RAG: pgvector, ingest, answers from chunks, says when nothing is found | 8 | Phase 11 | Not started: table ready |
| B9 | MCP: 2+ tools, 1 resource, 1 prompt, HTTP `/mcp` and stdio | 8 | Phase 12 | Not started |
| B10 | Auth: JWT, hashing, expiry, roles | 7 | Phase 3 | Done |
| B11 | Docker: Dockerfile and compose that really work | 5 | Phase 14 | Partial: database only |

## Phase 1: Backend foundation (2026-12-01)

Done:

- [x] uv project with `pyproject.toml` and `uv.lock`
- [x] Settings with startup validation, `.env.example`
- [x] JSON logging
- [x] Custom exceptions and one error response format
- [x] Async SQLAlchemy engine and session dependency
- [x] `/api/v1/health` and `/api/v1/health/ready`

Verified:

- 14 tests passed, Ruff and MyPy clean
- Server started with uvicorn and endpoints answered
- App refuses to start without required settings

Not verified yet:

- A real PostgreSQL connection (verified later, in Phase 2)

## Phase 2: Database design and migrations (2026-12-01)

Done:

- [x] `docker-compose.yml` with PostgreSQL 17 + pgvector on port 5433
- [x] Separate test database
- [x] SQLAlchemy models for 11 tables
- [x] Migration `0001`: tables, constraints, indexes, `vector` extension
- [x] Migration `0002`: no overlapping bookings or memberships

Verified:

- 27 tests passed on a real PostgreSQL, including a concurrent booking test
- Migrations apply, revert and apply again; models and migrations match
- Development database migrated to `0002`
- `/api/v1/health/ready` returned 200 with the real database

Notes:

- The database container was stopped once from outside shortly after the first start.
  After restarting it stayed up.

## Phase 3: Authentication and authorization (2026-12-01)

Done:

- [x] Argon2 password hashing and JWT access tokens
- [x] Register, login, `/auth/me`
- [x] `get_current_user` and `require_role`; role is read from the database
- [x] Admin APIs to list users and change role or active status
- [x] Pagination helper for list endpoints
- [x] `scripts/create_admin.py`

Verified:

- 63 tests passed, Ruff and MyPy clean
- Live server: register 201, login 200, me 200, no token 401, player on admin API 403

Left for later:

- No rate limit on login yet (security audit, Phase 13)
- No password change or reset, no logout (a token lives until it expires)

## Phase 4: Venues, courts, pricing (2026-12-01)

Done:

- [x] Venue CRUD and venue policy
- [x] Court CRUD with filter and search
- [x] Price rule CRUD with overlap check
- [x] Membership CRUD, `/memberships/me`
- [x] `scripts/seed.py` with demo data
- [x] Fixed: update responses showed unrounded values such as `2200` instead of `2200.00`

Verified:

- 101 tests passed, Ruff and MyPy clean
- Development database seeded (2 venues, 5 courts); second run created nothing
- Live server: listing, filters, price rules and policy

Assumptions to confirm:

- Price is per slot
- Weekend is Friday and Saturday (applied in Phase 5)
- A venue may close after midnight

## Needed from me

- [x] Start Docker Desktop (needed for Phase 2)
- [x] Product name confirmed: FUTSORA
- [x] Git email verified on GitHub account `MRS028`
- [ ] Create my admin account with `scripts/create_admin.py`
- [ ] Push to GitHub (I do this myself)
- [ ] Set `SEED_PASSWORD` in `.env` and run the seed script for demo accounts
- [ ] Create an SSLCommerz sandbox store (needed for Phase 6)
- [ ] Choose an LLM provider and get an API key (needed for Phase 9)
