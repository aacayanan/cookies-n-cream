#!/usr/bin/env bash
#
# Verify the C4 schema migration end to end against a real Postgres.
#
#   bash backend/db/verify/verify_c4_schema.sh
#
# Runs against a scratch database inside the existing compose `db` container
# (ice_track_c4_test). The dev database is never touched, and no second
# Postgres is started. psql is not required on the host — every statement is
# piped into the container's psql over stdin.
#
# Steps:
#   1. apply the baseline migration to the scratch database      (AC1)
#   2. apply the C1 forward migration
#   3. apply the C4 forward migration
#   4. run the acceptance assertions                             (AC1-5)
#   5. apply the C4 rollback and check the C1 shape is restored   (AC6)
#   6. re-apply the forward migration and re-run the assertions
#   7. drop the scratch database
#
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
INIT="$ROOT/backend/db/init"
DOWN="$ROOT/backend/db/down"
VERIFY="$ROOT/backend/db/verify"

BASELINE="01_schema.sql"
C1_FORWARD="02_20261202_c1_schema_expansion.sql"
C1_ROLLBACK="02_20261202_c1_schema_expansion.down.sql"
C1_ASSERTIONS="$VERIFY/c1_assertions.sql"
FORWARD="03_20261202_c4_shipments.sql"
ROLLBACK="03_20261202_c4_shipments.down.sql"
ASSERTIONS="$VERIFY/c4_assertions.sql"
ROLLBACK_ASSERTIONS="$VERIFY/c4_rollback_assertions.sql"

TEST_DB="ice_track_c4_test"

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

echo "==> [1/6] Applying the baseline migration ($BASELINE)"
psql_run "$TEST_DB" "$INIT/$BASELINE"

echo "==> [2/6] Applying the C1 forward migration ($C1_FORWARD)"
psql_run "$TEST_DB" "$INIT/$C1_FORWARD"

echo "==> [3/6] Applying the C4 forward migration ($FORWARD)"
psql_run "$TEST_DB" "$INIT/$FORWARD"

echo "==> [4/6] Running acceptance assertions"
psql_run "$TEST_DB" "$ASSERTIONS"

echo "==> [5/6] Applying the C4 rollback ($ROLLBACK) and checking the C1 shape"
psql_run "$TEST_DB" "$DOWN/$ROLLBACK"
psql_run "$TEST_DB" "$ROLLBACK_ASSERTIONS"

echo "==> [6/6] Re-applying the forward migration and re-running the assertions"
psql_run "$TEST_DB" "$INIT/$FORWARD"
psql_run "$TEST_DB" "$ASSERTIONS"

echo
echo "C4 schema verification passed."
echo "  AC1  a shipment carries boxes, a per-box method, a destination snapshot and a rate-derived cost"
echo "  AC2  tracking numbers are unique per organization, not globally"
echo "  AC3  a lost/damaged box stores problem, vendor and cost and stays traceable to the reshipment"
echo "  AC4  the shipping catalogue is maintained, org-scoped and region-aware"
echo "  AC5  shipment status survives until the later of full delivery and payment, plus 30 days"
echo "  AC6  the rollback restores the C1 shape"
