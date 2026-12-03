#!/usr/bin/env bash
#
# Verify the C3 schema migration end to end against a real Postgres.
#
#   bash backend/db/verify/verify_c3_schema.sh
#
# Runs against a scratch database inside the existing compose `db` container
# (ice_track_c3_test). The dev database is never touched, and no second
# Postgres is started. psql is not required on the host — every statement is
# piped into the container's psql over stdin.
#
# Steps:
#   1. apply the baseline migration to the scratch database      (AC1)
#   2. apply the C1 forward migration
#   3. apply the C4 forward migration
#   4. apply the C3 forward migration
#   5. run the acceptance assertions                             (AC1-3)
#   6. apply the C3 rollback and check the C4 shape is restored  (AC4)
#   7. re-apply the forward migration and re-run the assertions
#   8. drop the scratch database
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
INIT="$ROOT/backend/db/init"
DOWN="$ROOT/backend/db/down"
VERIFY="$ROOT/backend/db/verify"

BASELINE="01_schema.sql"
C1_FORWARD="02_20261202_c1_schema_expansion.sql"
C4_FORWARD="03_20261202_c4_shipments.sql"
FORWARD="04_20261202_c3_orders.sql"
ROLLBACK="04_20261202_c3_orders.down.sql"
ASSERTIONS="$VERIFY/c3_assertions.sql"
ROLLBACK_ASSERTIONS="$VERIFY/c3_rollback_assertions.sql"

TEST_DB="ice_track_c3_test"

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

echo "==> [1/7] Applying the baseline migration ($BASELINE)"
psql_run "$TEST_DB" "$INIT/$BASELINE"

echo "==> [2/7] Applying the C1 forward migration ($C1_FORWARD)"
psql_run "$TEST_DB" "$INIT/$C1_FORWARD"

echo "==> [3/7] Applying the C4 forward migration ($C4_FORWARD)"
psql_run "$TEST_DB" "$INIT/$C4_FORWARD"

echo "==> [4/7] Applying the C3 forward migration ($FORWARD)"
psql_run "$TEST_DB" "$INIT/$FORWARD"

echo "==> [5/7] Running acceptance assertions"
psql_run "$TEST_DB" "$ASSERTIONS"

echo "==> [6/7] Applying the C3 rollback ($ROLLBACK) and checking the C4 shape"
psql_run "$TEST_DB" "$DOWN/$ROLLBACK"
psql_run "$TEST_DB" "$ROLLBACK_ASSERTIONS"

echo "==> [7/7] Re-applying the forward migration and re-running the assertions"
psql_run "$TEST_DB" "$INIT/$FORWARD"
psql_run "$TEST_DB" "$ASSERTIONS"

echo
echo "C3 schema verification passed."
echo "  AC1  orders carries the display dates, shipping type and server-computed totals"
echo "  AC2  a reservation is a per-line, auditable claim on stock, distinct from shipment consumption"
echo "  AC3  order_payments records the date(s) and amount(s) payment was received"
echo "  AC4  the rollback restores the C4 shape"
