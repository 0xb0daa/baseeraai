# Repository instructions

Read docs/PROJECT_SPECIFICATION.md and docs/IMPLEMENTATION_STATUS.md before extending work. Run Python commands from the repository root with the locked environment. Follow README.md for the audit, training, figures, complete-ratio check and tests. Flutter commands run from frontend and use Flutter 3.38.7 with pubspec.lock.

Preserve the source CSVs in Dataset byte-for-byte. Audit and split manifests retain their hashes. Keep submitted company records separate from research data. Do not train on fabricated observations or evaluate cross-country transfer until feature transformations and target timing are verified.

Use shared/features.py for Polish feature projection and serving ratios. Fit preprocessing, resampling, feature selection and optimization on training folds only. Select calibration and decision thresholds without final test labels. Record model-selection evidence, checksums, and limitations when releasing an artifact.

Enforce company authorization before accessing data. Preserve historical assessment snapshots and generate reports from those copies. Keep local secrets, working databases, uploaded statements and unneeded build outputs out of version control.

Run relevant verification and update docs/IMPLEMENTATION_STATUS.md with observed outcomes, exact continuation steps and any blockers. Set SME_TEST_DATABASE_URL only to a disposable PostgreSQL database. The test fixture applies and rolls back migrations.

For the BaseeraAI public host, follow the production deployment notes in docs/IMPLEMENTATION_STATUS.md. Keep PostgreSQL on the Compose network and verify public HTTPS, API readiness and the rendered Flutter sign-in page after deployment changes.
