#!/usr/bin/env bash
set -euo pipefail

# Run on a backup host with a 0600 PGSERVICE/PGPASSFILE. The password is never
# passed on the command line and pg_dump output is written only to the
# explicitly supplied protected directory.
: "${BACKUP_DIR:?BACKUP_DIR must point to a protected backup directory}"
: "${BACKUP_NAME:?BACKUP_NAME must be a timestamped filename without a path}"

case "$BACKUP_NAME" in
  *[!A-Za-z0-9_.-]*) echo "BACKUP_NAME contains unsafe characters" >&2; exit 2 ;;
esac
mkdir -p -- "$BACKUP_DIR"
umask 077
target="$BACKUP_DIR/$BACKUP_NAME.dump"
if [[ -e "$target" ]]; then
  echo "Refusing to overwrite an existing backup: $target" >&2
  exit 2
fi

PGSERVICE="${PGSERVICE:?PGSERVICE must select the source database}" \
  pg_dump --format=custom --no-owner --no-acl --file="$target"
chmod 600 "$target"
pg_restore --list "$target" >/dev/null
printf 'backup=%s size_bytes=%s\n' "$target" "$(wc -c < "$target")"
