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
- [ ] Phase 1: core engine + eval harness
- [ ] Phase 2: API + data lifecycle
- [ ] Phase 3: Flutter app
- [ ] Phase 4: auth, entitlements, purchases
- [ ] Phase 5: policy + terms drafts
- [ ] Phase 6: Sentry scrubbing + release checklist
- [ ] Build artifacts: APK, Windows, macOS, iOS (unsigned) via GitHub Actions
