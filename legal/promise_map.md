# Policy promise → tested behavior

Every promise in the privacy policy and terms maps to code and an automated test.
Pending legal review.

| Promise | Implementation | Test |
|---|---|---|
| Raw text deleted 15 days after submission | `submission_texts.expires_at` with DB check `<= created_at + 15 days`; `purge_expired_texts()` hourly via pg_cron; `app/jobs/purge.py` | `supabase/tests/rls_test.sql` (retention check, purge); `server/tests/test_pg_repo.py::test_lifecycle`; `test_api.py::test_raw_text_deleted_after_15_days` |
| Deletion logged without content | `deletion_log` (id, reason, time only) | `rls_test.sql` (no text column); `test_api.py::test_delete_text_logs_without_content` |
| Score/date/label remain after text deletion | Separate `results` table | `test_pg_repo.py::test_lifecycle`; `test_api.py::test_raw_text_deleted_after_15_days` |
| Users can delete their texts | `DELETE /v1/scans/{id}/text`, `DELETE /v1/scans/text`; Settings screen | `test_api.py::test_delete_text_logs_without_content`; `test_pg_repo.py::test_user_delete_and_account_delete` |
| Opt out of training | `PUT /v1/me/training-opt-out`; skipped in `services/scans.run` | `test_api.py::test_training_opt_out` |
| Training data has no text or identifiers | `training_features` table without user id/text; `jobs/training_export.validate` | `test_api.py::test_training_export_has_no_text_or_ids`; `test_pg_repo.py::test_lifecycle`; `test_validate_rejects_identifiers` |
| Account deletion | `DELETE /v1/me`; cascades from `auth.users`; Settings screen | `test_api.py::test_delete_account`; `test_pg_repo.py::test_user_delete_and_account_delete` |
| Users cannot see each other's data | RLS on every table; API ownership checks | `rls_test.sql`; `test_api.py::test_users_cannot_see_each_others_scans` |
| No text sent to any AI service | Engine runs locally (no LLM, no external calls in `app/engine`) | Code review; `app/engine` has no network imports |
| Error reports scrubbed | `core/observability.scrub_event`; Flutter `observability.scrubEvent` | `test_sentry_scrub.py` (unit + end-to-end envelope) |
| Two 3-day trials per account, server-enforced | `services/entitlements.start_trial`; no client write endpoint; RLS read-only | `test_api.py::test_two_trials_only`, `test_trial_is_three_days`, `test_client_cannot_write_entitlement`; `rls_test.sql` |
| Purchases verified by the store on the server | `services/stores.py`; `POST /v1/purchases/verify` | `test_api.py` purchase tests (store sandboxes: pending credentials) |
| Registration required for any scan | `current_user` dependency on all scan routes; app opens on sign-in | `test_api.py::test_requires_sign_in`; app `Registration is required` test |
| Limits 25 MB / 25,000 words | `extract.py`, API, app counter | `test_engine.py::test_word_limit_rejected`, `test_file_limits`; `test_api.py::test_word_limit`; app word-counter test |
| Results are estimates, not proof | Explanation wording; disclaimers in app and reports | `test_engine.py::test_explanation_never_claims_proof` |
