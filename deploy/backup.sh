#!/bin/sh
set -eu
umask 077
cd /opt/tinir/app
install -d -m 700 /opt/tinir/backups
stage=$(mktemp -d /opt/tinir/backups/pg-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX)
docker compose exec -T db pg_dump -U tinir -d tinir -Fc > "$stage/tinir.partial"
docker compose exec -T db pg_restore --list < "$stage/tinir.partial" > /dev/null
mv "$stage/tinir.partial" "$stage/tinir.dump"
printf '%s\n' "$stage/tinir.dump"
