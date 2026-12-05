# Phase 0 report: Foundation

## 1. What was built

- Monorepo: `/app`, `/server`, `/supabase`, `/legal`, `/docs`, `/eval`.
- `/server`: FastAPI app with a health endpoint, settings that hold the spec's initial
  parameters as configurable values, and the score-fusion contract (fixed weights and the
  inconclusive band).
- `/supabase/migrations`: initial schema with RLS on every table, a 15-day retention check
  on raw text, a purge function with content-free logging, and an anonymized training table.
- `/app`: Flutter app for Android, iOS, Windows, and macOS. Arabic default with RTL,
  English, light and dark themes following the system, primary color `#0F4C5C`,
  bundled Noto Sans Arabic and Inter fonts (OFL), and a responsive shell
  (bottom navigation on phones, side rail on desktop).
- CI: secret scan (gitleaks), server lint and tests, migrations plus RLS tests on Postgres,
  Flutter format, analyze, and tests.

## 2. Results against acceptance criteria

| Criterion | Result |
|---|---|
| Repo builds | Flutter analyze: no issues. Server installs and imports. |
| Tests run | Server: 10 passed. Flutter: 3 passed (RTL in Arabic, LTR in English, phone vs desktop layout). Database: RLS and retention tests passed. |
| No secrets in repo | `.gitignore` blocks env and key files; gitleaks runs in CI on full history. |

Database tests check that every table has RLS, a user sees only their own rows, a client
cannot change entitlements or read training data, retention over 15 days is rejected, and
the purge deletes only expired text and logs it without content.

## 3. Parameters changed

None. All section 4 values are at their initial settings and are configurable.

## 4. Open risks and decisions

- A Supabase project must be created and linked before Phase 2. That writes to a live
  service and needs your approval.
- Native builds (iOS, macOS, Windows) were not run in this phase; CI runs on Linux.
  Platform builds are added in Phase 3.
- The 15-day retention is enforced in the database. Backup retention depends on the
  Supabase plan and must be disclosed in the policy (Phase 5).

## 5. Actions needing approval

None were taken. No live database, external account, key, or production setting was touched.
