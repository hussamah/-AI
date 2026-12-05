# Skills and connectors review (prompt section 0)

Reviewed on 2026-12-05 in the cloud build environment.

## Used

| Tool | Why | What it did |
|---|---|---|
| GitHub (gh CLI, git) | The repo is the deliverable | Branch, commits, pull request |
| Flutter SDK 3.50.2 (installed in the cloud container) | Validate the app builds and tests pass | `flutter analyze`, `flutter test` |
| PostgreSQL 16 (throwaway local instance) | Test migrations and RLS without touching a live database | Ran `supabase/tests/run.sh` |
| Python 3 + ruff + pytest | Server lint and tests | Ran in container and CI |

## Available but not used yet (later phases)

| Tool | Phase | Note |
|---|---|---|
| `dart-flutter:*` skills (localization, responsive layout, widget tests) | 3 | Will guide the full UI build |
| `anthropic-skills:pdf`, `anthropic-skills:docx` | 2-3 | Reference for report export with Arabic shaping |
| `security-review`, `claude-security` | Each phase | Security review before each phase sign-off |

## Missing connectors

| Connector | Purpose | Impact now |
|---|---|---|
| Supabase | Create/link the project, apply migrations to a live database | None. Migrations are tested locally; applying them to a live project needs your approval |
| Sentry | Create the project and DSN | None until Phase 6 |

## Skipped as unrelated

Canva, Figma, ElevenLabs, Slack, Vercel, Cloudflare, sales, marketing, and similar tools.
