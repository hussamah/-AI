#!/usr/bin/env bash
# Applies migrations to a throwaway Postgres and runs RLS tests. Never targets a live project.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${PGDATABASE:=detector_test}"
psql -v ON_ERROR_STOP=1 -q -f tests/auth_stub.sql
for f in migrations/*.sql; do psql -v ON_ERROR_STOP=1 -q -f "$f"; done
psql -v ON_ERROR_STOP=1 -q -f tests/rls_test.sql
