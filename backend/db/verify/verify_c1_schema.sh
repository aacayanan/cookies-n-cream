#!/usr/bin/env bash
#
# Verify the C1 schema migration end to end against a real Postgres.
#
#   bash backend/db/verify/verify_c1_schema.sh
#
# Runs against a scratch database inside the existing compose `db` container
# (ice_track_c1_test). The dev database is never touched, and no second
# Postgres is started. psql is not required on the host — every statement is
# piped into the container's psql over stdin.
#
# Steps:
#   1. apply the baseline migration to the scratch database      (AC1)
#   2. apply the C1 forward migration
#   3. run the acceptance assertions                             (AC2-5)
#   4. apply the C1 rollback and check the baseline is restored   (AC6)
#   5. re-apply the forward migration and re-run the assertions
#   6. drop the scratch database
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
INIT="$ROOT/backend/db/init"
DOWN="$ROOT/backend/db/down"
VERIFY="$ROOT/backend/db/verify"

BASELINE="01_schema.sql"
FORWARD="02_20261202_c1_schema_expansion.sql"
ROLLBACK="02_20261202_c1_schema_expansion.down.sql"

TEST_DB="ice_track_c1_test"

# The scratch database is dropped on exit, so refuse to run against anything
# that does not look like a throwaway.
if ! [[ "$TEST_DB" =~ ^ice_track_.*_test$ ]]; then
  echo "refusing to drop '$TEST_DB' — test database names must match ^ice_track_.*_test$" >&2
  exit 1
fi

cd "$ROOT"

psql_run() {
  local database="$1"
  local file="$2"
  docker compose exec -T db \
    psql -U ice_track -d "$database" -v ON_ERROR_STOP=1 -q -f - < "$file"
}

echo "==> Waiting for the compose db service"
docker compose up -d --wait db

cleanup() {
  echo "==> Dropping scratch database $TEST_DB"
  docker compose exec -T db dropdb -U ice_track --if-exists "$TEST_DB" >/dev/null 2>&1 || true
}
trap cleanup EXIT

echo "==> Recreating scratch database $TEST_DB"
docker compose exec -T db dropdb -U ice_track --if-exists "$TEST_DB" >/dev/null 2>&1 || true
docker compose exec -T db createdb -U ice_track "$TEST_DB"

echo "==> [1/5] Applying the baseline migration ($BASELINE)"
psql_run "$TEST_DB" "$INIT/$BASELINE"

echo "==> [2/5] Applying the C1 forward migration ($FORWARD)"
psql_run "$TEST_DB" "$INIT/$FORWARD"

echo "==> [3/5] Running acceptance assertions"
psql_run "$TEST_DB" "$VERIFY/c1_assertions.sql"

echo "==> [4/5] Applying the C1 rollback ($ROLLBACK) and checking the baseline"
psql_run "$TEST_DB" "$DOWN/$ROLLBACK"
psql_run "$TEST_DB" "$VERIFY/c1_rollback_assertions.sql"

echo "==> [5/5] Re-applying the forward migration and re-running the assertions"
psql_run "$TEST_DB" "$INIT/$FORWARD"
psql_run "$TEST_DB" "$VERIFY/c1_assertions.sql"

echo
echo "C1 schema verification passed."
echo "  AC1  forward migration applies cleanly on top of the baseline"
echo "  AC2  distinct shipping/billing addresses + preferred/ok/shaky status"
echo "  AC3  inventory changes record actor and time; removals keep history"
echo "  AC4  available stock is distinct from committed stock"
echo "  AC5  planned receipts have an expected date and convert to stock"
echo "  AC6  the rollback restores the baseline schema"
