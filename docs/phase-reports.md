# Phase reports (1 to 6)

The owner asked (2026-12-05) to run all phases without stopping for approval. Each phase
below follows the reporting format in the project instructions.

## Phase 1: Core engine
1. **Built:** `server/app/engine/` (normalization, extraction, statistics, structure +
   invisible characters + watermark/C2PA signals, classifier, fusion, explanations) and
   `eval/` (data fetch, open-weight generation, training, evaluation). The `Eval` workflow
   runs on GitHub runners and commits trained models and `eval/reports/phase1.md`.
2. **Results** (test split, fused score with initial weights; full detail in
   `eval/reports/phase1.md`):

   | Group | AUROC | Precision | Recall | FPR | Inconclusive |
   |---|---|---|---|---|---|
   | All | 0.996 | 99.2% | 97.6% | 0.6% | 4.6% |
   | Arabic MSA | | | 98.5% | 0.0% | 6.2% |
   | English | | | 96.2% | 1.2% | 2.9% |
   | Iraqi dialect | | | (6 AI samples only) | not measurable | |

   Per engine AUROC: classifier 0.993, statistics 0.962, structure 0.658 (weak).
   Candidate `roberta-base-openai-detector` (MIT): English 0.957, Arabic 0.726, not adopted;
   a char n-gram classifier trained on open-weight data is used instead.
   Latency: 320 words 0.013 s, 25,000 words 0.57 s (target under 15 s met).
3. **Parameters:** best validation weights 40/20/40 gave AUROC 0.9972 vs 0.9965 for 60/30/10
   but doubled the inconclusive share (9.2% vs 5.1%), so the initial weights are kept.
   Band 40 to 60 holds 4.6% of cases (45 to 55: 1.6%, 35 to 65: 8.5%); kept. File and word
   limits and trial length unchanged (no evidence to change them yet).
4. **Risks:** the classifier is trained on one generator family (Qwen2.5, Apache-2.0) and
   on Wikipedia as human text; accuracy on other generators and other human genres is not
   yet measured. No human Iraqi-dialect text was available, so the false-positive rate on
   Iraqi dialect cannot be measured until a licensed set is collected.
5. **Approvals:** none needed (no live data, no external party received user data).

## Phase 2: API and data lifecycle
1. **Built:** `server/app/api/`, `server/app/db/repo.py`, `server/app/jobs/`,
   `supabase/migrations/20261205010000_lifecycle.sql`, reports in `server/app/report/`.
2. **Results:** raw text deleted on schedule and logged without content (DB, repository
   and API tests); training export holds no raw text or identifiers (tests).
3. **Parameters:** `sync_max_words = 5000` (inputs above run as background jobs).
4. **Risks:** background jobs run in-process; a restart drops in-flight jobs (they stay
   `queued`). A worker queue is the next step if volume grows.
5. **Approvals:** none taken.

## Phase 3: Flutter app
1. **Built:** `app/lib/` screens for sign-in, scan, result, history, subscription,
   settings, policy. Screenshots in `docs/screenshots/` (both themes, both languages,
   phone and desktop, mixed Arabic/English).
2. **Results:** widget tests for RTL/LTR, responsive layout, word counter warning, scan
   flow and labeled paragraph colors. Native builds for all four platforms in `build.yml`.
3. **Parameters:** none changed.
4. **Risks:** RTL verified in widget tests and screenshots on Linux; on-device checks on
   each platform still needed.
5. **Approvals:** none.

## Phase 4: Auth, entitlements, payments
1. **Built:** Supabase JWT verification, server entitlements (two 3-day trials), store
   verification for Apple, Google Play and Microsoft Store, app purchase flow.
2. **Results:** API tests show trials cannot exceed two, the client has no write path,
   and a receipt cannot unlock a second account. Store sandbox tests need store
   credentials (not available).
3. **Parameters:** trial length 3 days, 2 trials (initial values).
4. **Risks:** Windows purchases need the Microsoft Store SDK plugin; store server
   notifications (renewals/refunds) are not wired yet, so status refreshes on the next
   verification.
5. **Approvals:** none.

## Phase 5: Privacy and terms
1. **Built:** `legal/privacy_{ar,en}.md`, `legal/terms_{ar,en}.md`, `legal/promise_map.md`;
   in-app policy screens and delete-account link.
2. **Results:** every promise maps to a tested behavior (see promise map).
3. **Risks:** placeholders for operator, contact, backup period and minimum age.
4. **Approvals:** text is marked pending legal review.

## Phase 6: Observability and release
1. **Built:** Sentry in server and app with scrubbing; `docs/release-checklist.md`.
2. **Results:** scrubbing tests pass (a test string with personal text does not appear in
   the captured Sentry envelope).
3. **Risks:** release depends on the owner-side items in the checklist.
