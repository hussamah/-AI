# Architecture

## Repository layout

| Path | Contents |
|---|---|
| `/app` | Flutter client (Android, iOS, Windows, macOS). RTL-first, Arabic default. No detection logic. |
| `/server` | FastAPI server. All detection logic lives here. |
| `/supabase` | Database migrations (the only way schema changes are made) and RLS tests. |
| `/eval` | Evaluation harness and metrics reports. |
| `/legal` | Policy and terms drafts, pending legal review. |
| `/docs` | Architecture, decisions, phase reports. |

## Core engine (Phase 1)

```
text -> normalize/extract -> [classifier 60%] [statistics 30%] [structure + invisible chars 10%]
                          -> fixed weighted average -> label (40%-60% = inconclusive)
                          -> paragraph scores + 3-5 explanation points
```

Watermark and C2PA checks run only when signals are present. No LLM is used anywhere in the
engine, and text is never sent to a third-party AI service.

## Data boundaries

- Raw text lives only in `submission_texts`, with `expires_at <= created_at + 15 days`
  enforced by a database check. `purge_expired_texts()` deletes expired rows and writes an
  id-only entry to `deletion_log`.
- Scores, labels, and history live in separate tables, so they survive the text deletion.
- `training_features` has no user id and no raw text column.
- Clients use the Supabase anon key plus the user's session. RLS limits them to reading their
  own rows. Entitlements, results, and purchases are written only by the server.

## Later layers

`submissions.layer` (`personal`, `educational`, `professional`, `commercial`) lets later layers
reuse the same engine and tables. Educational, professional, and commercial features add
tables and endpoints; they do not change the engine.
