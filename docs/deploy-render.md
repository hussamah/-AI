# Deploying the API on Render (free testing environment)

Render's Blueprint flow (`render.yaml`) asks for a payment card even for free services, so the
free path is a manual Web Service with the native Python runtime:

1. Render dashboard > New > Web Service > Public Git Repository:
   `https://github.com/hussamah/-AI`
2. Settings: Name `detector-api`, Region Frankfurt, Branch `claude/project-thread-8f1ged`,
   Root Directory `server`, Language Python 3, Build Command `pip install .`,
   Start Command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, Instance Type Free.
3. Environment variables (secrets stay in Render, never in the repo):
   - `PYTHON_VERSION` = `3.12.8`
   - `DETECTOR_SUPABASE_URL` = `https://jmfcmiteecoczrwthkui.supabase.co`
   - `DETECTOR_DATABASE_URL` = Supabase > Connect > Session pooler string (IPv4), password filled in
   - `DETECTOR_SENTRY_DSN` (optional)
4. After it is Live, the service URL becomes the app's `API_BASE_URL`.

A service created from a public repository URL does not auto-deploy: use Manual Deploy >
Deploy latest commit after server changes. `render.yaml` describes the same service for
accounts with a card on file.

Notes:
- JWTs are verified with the project's public JWKS (ES256, checked 2026-12-05), so no JWT
  secret is needed.
- The free tier sleeps after about 15 minutes idle. The app pings `/health` at start-up to
  wake it, and the first scan after a sleep can take up to a minute.
- This is a testing environment, not production.
