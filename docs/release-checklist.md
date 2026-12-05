# Release checklist — Iraq only (Phase 6)

Other countries follow prompt rule 2.15: each one only after its legal review and dialect
accuracy testing. Status: `[x]` done and verified in this repo, `[ ]` needs the owner or a
service account.

## Engineering
- [x] CI green: secret scan, server lint/tests, migrations + RLS tests, Postgres repository tests, Flutter analyze/tests
- [x] Sentry scrubbing tests pass (server: unit + end-to-end envelope; app: scrubbing hooks)
- [x] No secrets in the repo (gitleaks on full history)
- [x] Raw text deletion after 15 days tested (DB, repository, API)
- [x] Training export contains no raw text or identifiers (tested)
- [x] Entitlements enforced on the server; client cannot write them (API + RLS tests)
- [ ] Phase 1 evaluation report reviewed by the owner (eval/reports/phase1.md)
- [ ] Iraqi-dialect human validation set collected and measured (see Phase 1 report)

## Backend setup (owner / connected services)
- [ ] Supabase project created; migrations in `supabase/migrations` applied in order
- [ ] Auth providers enabled: Email, Google, Apple; redirect URL `app.detector.detector://login-callback`
- [ ] Confirm `pg_cron` job `purge-expired-texts` is scheduled (or run `python -m app.jobs.purge` hourly)
- [ ] Confirm the Supabase plan's backup retention and put the number in both policies (placeholder in section 4)
- [ ] Server deployed (Dockerfile in `server/`) with env: `DETECTOR_DATABASE_URL`, `DETECTOR_SUPABASE_URL`, `DETECTOR_SENTRY_DSN`, store credentials
- [ ] Sentry projects (server + app) created; DSNs set as env/`SENTRY_DSN_APP` secret
- [ ] GitHub repository variables for app builds: `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `API_BASE_URL`

## Stores
- [ ] Subscription products `detector_monthly`, `detector_yearly` created in each store
- [ ] Apple: App Store Server API key (issuer id, key id, private key) set on the server; Sign in with Apple capability enabled
- [ ] Google Play: service account with Android Publisher access set on the server; upload keystore created
- [ ] Microsoft Store: Azure AD app for collections API; Windows Store purchase plugin added to the app
- [ ] Sandbox purchase verified end to end for each store
- [ ] Release signing: Android keystore, Apple certificates/profiles, Windows MSIX signing

## Legal and listing
- [ ] Privacy policy and terms reviewed by counsel for Iraq; placeholders filled; "pending legal review" banner removed only after sign-off
- [ ] Policy hosted at a public URL for store listings
- [ ] In-app links: privacy policy, terms, delete account (present in Settings)
- [ ] Store privacy labels / Data safety forms filled from `legal/promise_map.md`
- [ ] Store availability limited to Iraq
