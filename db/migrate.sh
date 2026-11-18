#!/bin/bash
set -euo pipefail
export PGOPTIONS="-c search_path=pawly,public -c timezone=UTC"
cd /db
{
  cat <<'SQL'
SELECT pg_advisory_lock(751031);
CREATE SCHEMA IF NOT EXISTS pawly;
CREATE TABLE IF NOT EXISTS pawly.migrations (
 version text PRIMARY KEY, digest text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now()
);
SQL
  for f in migrations/*.sql; do
    digest=$(sha256sum "$f" | cut -d' ' -f1)
    cat <<SQL
SELECT EXISTS(SELECT FROM migrations WHERE version='$f') AS applied \\gset
\\if :applied
DO \$\$ BEGIN
 IF NOT EXISTS(SELECT FROM migrations WHERE version='$f' AND digest='$digest') THEN
   RAISE EXCEPTION 'Modified migration $f';
 END IF;
END \$\$;
\\else
BEGIN;
\\i $f
INSERT INTO migrations(version,digest) VALUES ('$f','$digest');
COMMIT;
\\endif
SQL
  done
} | psql -X -q -v ON_ERROR_STOP=1
