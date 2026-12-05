# Server hosting on Vercel (free plan)

The FastAPI server runs as a Vercel Python function (`server/api/index.py`, `server/vercel.json`,
region `fra1`, next to the Supabase project in eu-central-1).

- Project: `detector-api`, root directory `server`, production branch `claude/project-thread-8f1ged`.
- URL: https://detector-api-iota.vercel.app (`/health` returns `{"status":"ok"}`).
- Database settings come from the Supabase integration for Vercel, linked to this project only.
  It sets `POSTGRES_URL` (Supavisor pooler) and `SUPABASE_URL`, among others. The server reads
  `POSTGRES_URL` first (it holds the current password) and falls back to `DETECTOR_DATABASE_URL`. A direct `db.<ref>.supabase.co` host (IPv6 only) is moved to the IPv4 pooler, and parameters libpq does
  not know (`app.db.repo.integration_dsn`). No secret is stored in the repository.
- The integration also sets the service-role and secret keys on Vercel. They stay server-side;
  the app build only receives the public URL and publishable key.
- Environment variable changes take effect on the next deployment.

Render was dropped because both of its paths asked for a payment card.
