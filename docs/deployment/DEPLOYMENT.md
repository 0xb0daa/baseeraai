# Deployment and operations

## Development

Run Docker Compose from the repository root. The frontend image builds static assets with Flutter 3.38.7 from its upstream source and precaches the web toolchain. The default web port binds to loopback, and development cookies work over HTTP. PostgreSQL and the backend are on the container network. The migration job runs after PostgreSQL is healthy. A trained artifact and its sidecar SHA-256 manifest are mounted read-only, and readiness returns 503 if the active model is absent.

For host development, set COOKIE_SECURE=false, DATABASE_URL to a dedicated development database, and JWT_SECRET to a random secret of at least 32 bytes. On an isolated SQLite sandbox create the local directory, use sqlite:///local/sme.sqlite and run `uv run alembic -c backend/alembic.ini upgrade head` before starting `uv run uvicorn backend.main:app`. Use the included reverse proxy for browser session testing, or configure the frontend API_BASE and the exact approved development origin.

## HTTPS

Provision DNS and a certificate for the deployment host. Put fullchain.pem and privkey.pem in the directory specified by TLS_DIRECTORY and set CORS_ORIGINS to a JSON list containing the exact HTTPS origin. Run `docker compose -f docker-compose.yml -f docker-compose.prod.yml up --build -d`. Enable certificate renewal, reload Nginx after renewal, and keep the backend unexposed. The proxy sets trusted forwarding headers. Treat other containers on its network as trusted. For an external PostgreSQL deployment, use a provider-issued CA and sslmode=verify-full in DATABASE_URL. Limit database access to the application and operators.

The infrastructure uses local extraction with a bounded subprocess, accepts PDF/XLSX/UTF-8 CSV, and caps upload size. Enable OCR_ENABLED only after testing the recognition quality for target statements. The image includes English and Arabic OCR language packs. Files with ambiguous amounts require review. Original bytes are discarded after extraction by default. Set DOCUMENT_RETENTION_DAYS to a positive value, up to 90, to keep originals in PostgreSQL. Run the maintenance command daily to purge expired originals and refresh sessions: docker compose exec backend python -m backend.maintenance. Keep system logs free of submitted statements and tokens.

## Artifact provenance and updates

Export deployment artifacts from the locked training workflow. Review the sidecar manifest against the generated experiment record and distribute both through a controlled channel. Joblib artifacts deserialize Python objects. Only install artifacts generated or verified by trusted maintainers. A checksum protects integrity after distribution and relies on a trusted manifest. Restart the backend to discover new artifacts, then activate a compatible model through an authenticated administrator. A model identifier is immutable once recorded by the application. Assign a new identifier for changed artifacts with the training command's --release option. Use --artifact with a distinct file name to keep previously deployed versions. Keep prior artifacts and model records for reproducibility. Historical report downloads use stored snapshots.

## PostgreSQL backup and restore

Use a dedicated administrative backup credential and encrypted storage. Produce a consistent logical backup with `docker compose exec -T db pg_dump -U sme -d sme -Fc > backup.dump` from a binary-safe shell. Keep copies of approved model manifests, research artifacts and versioned migration code alongside backup metadata. Restore to a separately named database or isolated instance with `pg_restore --exit-on-error --no-owner -d RESTORE_DB backup.dump`. Check migration head, row counts, readiness and a historical report against the restored database before considering cutover. Do not restore over a live instance. Rehearse and record recovery time.

Delete extracted document records when no longer needed. Restrict database and backup retention to the agreed retention window. A company archive hides it from regular users. Permanent company data removal, audit-record retention and backup expiry are operator responsibilities and require an approved privacy policy before commercial use.

## Commercial readiness

Require independent model validation on representative Egyptian SMEs, security and privacy review, monitored service-level objectives, model drift monitoring, incident response, and any applicable financial or regulatory review before using the platform in commercial decisions.



