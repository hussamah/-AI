# Deploying the API on Render (testing environment)

The API runs from `server/Dockerfile`. `render.yaml` at the repo root is a Render Blueprint
for a free web service in Frankfurt that deploys this branch automatically on each push.

1. Sign in to Render (free) and open:
   https://render.com/deploy?repo=https://github.com/hussamah/-AI
2. Fill in the secrets when Render asks (they stay in Render, never in the repo):
   - `DETECTOR_SUPABASE_URL`: the Supabase project URL (`https://<ref>.supabase.co`).
   - `DETECTOR_DATABASE_URL`: Supabase > Connect > **Session pooler** connection string
     (IPv4), with the database password filled in.
   - `DETECTOR_SENTRY_DSN`: the server DSN from Sentry (optional).
3. When the deploy is live, copy the service URL (`https://detector-api-xxxx.onrender.com`).
   The app is then built with `API_BASE_URL` set to it.

Notes:
- JWTs are verified with the project's public JWKS, so no JWT secret is needed.
- The free tier sleeps after about 15 minutes idle. The app pings `/health` at start-up to
  wake it, and the first scan after a sleep can take up to a minute.
- This is a testing environment, not production.
