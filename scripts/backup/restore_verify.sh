#!/usr/bin/env bash
set -euo pipefail

# Restore into a newly-created, isolated database selected by PGSERVICE. This
# intentionally does not use --clean or --create and never points at the live
# database. Run the invariant query after pg_restore and retain its output with
# the RPO/RTO record.
: "${BACKUP_FILE:?BACKUP_FILE must be an existing custom-format dump}"
: "${PGSERVICE:?PGSERVICE must select the isolated restore database}"
if [[ ! -f "$BACKUP_FILE" ]]; then
  echo "Backup file does not exist" >&2
  exit 2
fi

pg_restore --exit-on-error --no-owner --no-acl --dbname="${PGDATABASE:?PGDATABASE must name the isolated restore database}" "$BACKUP_FILE"
psql --set ON_ERROR_STOP=1 --command "
SELECT 'bookings' AS table_name, count(*) AS rows FROM bookings
UNION ALL SELECT 'payments', count(*) FROM payments
UNION ALL SELECT 'refunds', count(*) FROM refunds
UNION ALL SELECT 'inventory_holds', count(*) FROM inventory_holds;
SELECT COUNT(*) AS oversell_anomalies
FROM tour_departures
WHERE confirmed_seats + active_hold_seats > max_capacity;
" >/dev/stdout
