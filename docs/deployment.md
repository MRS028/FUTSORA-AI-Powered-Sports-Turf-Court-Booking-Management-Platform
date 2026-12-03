# Free deployment: Neon + Render + Vercel

| Part | Service | Free plan note |
|---|---|---|
| Database | [Neon](https://neon.tech) PostgreSQL | 0.5 GB, pgvector and btree_gist are available |
| API | [Render](https://render.com) web service (Docker) | sleeps after 15 min idle, the first request then takes about 50 seconds |
| Website | [Vercel](https://vercel.com) | static site |
| Pictures | Cloudinary | same account as in development |

Nothing here is verified against a live account yet. These are the steps the project is prepared for.

## 1. Database (Neon)

1. Create a project and a database. Copy the connection string.
2. Change its start and its option so the app's driver accepts it:
   `postgresql://user:pass@host/db?sslmode=require` becomes
   `postgresql+asyncpg://user:pass@host/db?ssl=require` (this is your `DATABASE_URL`).
3. In the Neon SQL editor run once (the exclusion constraint that stops double bookings needs the first one):
   ```sql
   CREATE EXTENSION IF NOT EXISTS btree_gist;
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
   The tables are created by the migrations when the API starts (`docker-entrypoint.sh`).

## 2. API (Render)

1. Push the repository to GitHub, then in Render choose **New > Blueprint** and pick the repository.
   `render.yaml` describes the service. Secrets are not in the file: Render asks for every value marked `sync: false`.
2. Fill in: `DATABASE_URL`, `LLM_MODEL`, `LLM_API_KEY`, the SSLCommerz store id and password,
   `SMTP_USER`, `SMTP_PASS` (a Google app password), `EMAIL_FROM`, the three Cloudinary values,
   and `FRONTEND_URL` (the Vercel address, step 3).
3. After the first deploy you know the API address, for example `https://futsora-api.onrender.com`. Set:
   - `PAYMENT_SUCCESS_URL` = `<api>/api/v1/payments/sslcommerz/success`
   - `PAYMENT_FAIL_URL` = `<api>/api/v1/payments/sslcommerz/fail`
   - `PAYMENT_CANCEL_URL` = `<api>/api/v1/payments/sslcommerz/cancel`
   - `PAYMENT_IPN_URL` = `<api>/api/v1/payments/sslcommerz/ipn` (and the same address in the SSLCommerz panel)
4. The app refuses to start in production if a required secret is missing, so a wrong setup shows in the Render log.
5. Check `<api>/api/v1/health/ready`.

Without the embedding service (`EMBEDDING_SERVICE_URL`) the assistant still answers about courts, slots, prices and
bookings, but it cannot search the venue rules (the free plan has no memory for the embedding model).

## 3. Website (Vercel)

1. Import the repository, set **Root Directory** to `Frontend`.
2. Environment variable `VITE_API_URL` = the API address from step 2 (no trailing slash).
3. `Frontend/vercel.json` already sends every path to `index.html`, so page refresh and the e-mail links work.
4. Put the Vercel address in `FRONTEND_URL` on Render. It is used for CORS and for the links in e-mails.

## 4. First admin

The demo seed refuses to run in production. Create the admin once from your computer, with `DATABASE_URL` pointing
to Neon and `APP_ENV=production`:

```powershell
uv run --directory Backend python -m scripts.create_admin
```

Then add venues from the admin panel (pictures are uploaded to Cloudinary there).

## Limits to know

- The rate limiter keeps its counters in memory. This is correct for one worker, which is what the free plan runs.
  With several workers each would count alone; use Redis then.
- The first request after idle is slow (Render free sleeps). Unpaid booking holds are released when the next request
  touches bookings, not by a timer, so an idle server needs no extra job.
- Use the SSLCommerz **sandbox** until the live store is approved. Never put live keys in the repository.
