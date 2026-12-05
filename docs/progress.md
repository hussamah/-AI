# Build progress (resume point)

Owner instruction (2026-12-05): proceed through all phases without asking for approval,
notify when done with installable files (APK etc.). If interrupted, resume from here.

Branch: `claude/project-thread-8f1ged`. PR #1 = Phase 0 (CI green).

Environment notes:
- Cloud container cannot reach huggingface.co or wikipedia.org (proxy policy).
  Work that needs them (model download, eval data, eval runs) runs in GitHub Actions.
- Flutter SDK 3.50.2 at /opt/flutter (reinstall if container is fresh).
- No Supabase / Sentry / store credentials: everything built against local/test setups.

## Status
- [x] Phase 0: foundation
- [x] Phase 1: core engine + eval harness (models trained, report in eval/reports/phase1.md)
- [~] Phase 2: API + data lifecycle (code + tests done; Postgres repo tested in CI)
- [~] Phase 3: Flutter app (all screens, tests, screenshots in docs/screenshots; native builds via build.yml)
- [~] Phase 4: server entitlements + store verification done; app purchase flow (Android/iOS/macOS); Windows store pending
- [x] Phase 5: policy + terms drafts (legal/, promise_map.md)
- [~] Phase 6: server Sentry + scrubbing tests done; app Sentry + release checklist pending
- [x] Build artifacts: APK, Windows, macOS, iOS (unsigned) on the `preview` release

Remaining (needs owner): live Supabase project (separate thread), store signing and credentials, human Iraqi-dialect data, legal review.
