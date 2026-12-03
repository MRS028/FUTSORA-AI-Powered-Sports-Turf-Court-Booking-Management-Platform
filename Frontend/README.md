# FUTSORA Frontend

React 19 + TypeScript + Vite, Tailwind CSS 4 and shadcn/ui (Base UI). Server data with TanStack Query,
forms with React Hook Form + Zod, state with Zustand, routing with React Router, charts with Recharts.

```powershell
npm install
npm run dev
```

The dev server runs on <http://localhost:5173> and proxies `/api` to the API on port 8000, so no CORS setup is
needed in development. Start the database and the API first (see the main README).

| Command | What it does |
|---|---|
| `npm run dev` | development server |
| `npm run build` | type-check and production build into `dist/` |
| `npm run lint` | oxlint |
| `npm test` | Vitest unit tests |
| `npm run gen:api` | rebuild `src/api/schema.d.ts` from the backend OpenAPI (run after API changes) |

Structure: `src/api` (client, generated types, query hooks), `src/pages`, `src/components`
(`ui` = shadcn, `layout`, `common`), `src/stores` (auth token, theme), `src/lib`.

The browser keeps only the access token. The user and role are always loaded from `/auth/me`; the role is never
read from the token.

## Deploying

`npm run build` makes static files in `dist/`. `vercel.json` sends every path to `index.html` (single page app).
When the site and the API have different addresses, copy `.env.example` to `.env` and set `VITE_API_URL`
(the API origin, no trailing slash). The API needs `FRONTEND_URL` set to the site address for CORS.
