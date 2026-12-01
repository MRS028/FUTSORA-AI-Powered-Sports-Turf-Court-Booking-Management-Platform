# Progress Tracker

| Phase | Work | Status |
|---|---|---|
| 0 | Repository inspection and plan | Done |
| 1 | Backend foundation | Done |
| 2 | Database design and migrations | Done |
| 3 | Authentication and authorization | Next |
| 4 | Venues, courts, pricing | Not started |
| 5 | Booking engine and availability | Not started |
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

## Needed from me

- [x] Start Docker Desktop (needed for Phase 2)
- [ ] Add the project document and marking rubric to the repository folder
- [ ] Confirm the product name: SlotSathi or FUTSORA
- [ ] Confirm the Git email is verified on GitHub account `MRS028`
- [ ] Create an SSLCommerz sandbox store (needed for Phase 6)
- [ ] Choose an LLM provider and get an API key (needed for Phase 9)
