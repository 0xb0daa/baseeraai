# Implementation status

## Frontend design refresh — 2026-12-11

- Updated `frontend/` toward the supplied BaseeraAI v2 layout: explicit light and dark color schemes, locally bundled Inter regular/semibold/bold fonts, a responsive wide sidebar and narrow navigation, split authentication screen, session panel, assessment stepper and review layout, live client-side period/accounting checks, selectable statement methods and candidates, ratio tiles, score gauge, diverging SHAP bars, history comparison, and responsive research charts and tables. Research now renders the dataset inventory as a horizontally scrollable table, labels confusion-matrix axes, follows the selected candidate throughout its detail panel, and reads the deployed horizon/threshold from `/model/info` when the selected row is the active model. Corrected the gauge arc bounds, reporting-period month labels, and dashboard warning styling.
- Kept the existing API routes and required test copy and field ordering. Company and dashboard UI reads tolerate missing optional fields. Dashboard latest-assessment payloads include explanation contributions, so Top drivers can be shown without a backend change. The dashboard API does not return an `input_method`; the optional Input row is therefore omitted. The assessment snapshot plus `/model/info` expose the fields used for model details, including manifest test metrics when present.
- Added widget tests for period length, accounting/required-account checks, history compatibility, and company rows where the API omits `size`.
- The Figma file opened to an overview canvas, but individual frame inspection was blocked by its sign-in gate. The implementation used the supplied detailed frame specifications and token values.
- Verification blocker: searched the checkout, ignored `flutter-sdk/` location, user profile, common tool directories, Android SDK folders and available drives for Flutter/Dart executables; none were present. Flutter and Dart commands therefore remain unavailable. Docker is installed but its engine is not running. The new Flutter tests were not executed; the Chrome journey was not run; the web release and bundled-font loading were not verified. The earlier SDK transfer was interrupted and left no usable SDK; no further download was made after the user requested none.
- API field findings: dashboard assessments include SHAP contributions, so Top drivers can render. Dashboard payloads do not include `input_method`, so the optional Input row stays omitted. Research candidates do not include a per-candidate horizon; the selected active model's horizon is available from `/model/info`, while another candidate's horizon stays unavailable unless the API supplies it. No backend changes were made.
- Non-Flutter checks observed: `git diff --check` passed; Python YAML parsing confirmed `pubspec.yaml` declares the Inter family; FontTools opened the three bundled TTF assets. No files under `Dataset/`, `ml/artifacts/`, or backend were changed.
- Continuation: when Flutter 3.38.7 is available locally, from `frontend/` run `flutter pub get`, `dart format lib test`, `flutter analyze`, `flutter test`, `flutter test integration_test/journey_test.dart -d chrome`, and `flutter build web --release`; inspect the release's font asset request and update this section with the actual results.

## Completed stages

- Read the full specification. All six source CSVs were audited, and SHA-256 checks verified that their observed contents match the inventory. Dataset summaries, outlier and missingness figures, preprocessing decisions, canonical ratio definitions, split manifests and the compatibility matrix are in ml/results.
- Executed E01 and E02 using local data. The reproducible pipeline compares logistic regression, random forest, LightGBM and a prior baseline, with fold-local preprocessing, class imbalance strategies, L1, information and correlation feature selection, Optuna, separate calibration and threshold subsets, and untouched holdouts. Executed the exploratory notebook, generated publication figures, and ran the training-only LightGBM early-stopping sensitivity comparison.
- Scientifically screened E03–E07. The Taiwanese inverse transforms and equivalent outcome window cannot be established from the release. Cross-country and pooled experiments have no metric estimates.
- Packaged a fitted and checksummed random forest, implemented model-driven financial forms, ratio validation, OOD warnings, SHAP and benchmark scoring, and created the model card. The selected model has no Egyptian SME validation.
- Implemented FastAPI authentication, company memberships and isolation, financial period/statement workflows, PDF/XLSX/CSV document extraction with required review, optional OCR, stored historical assessment snapshots, dashboards, research views, PDF reports and administration. Alembic migrations support SQLite for development and PostgreSQL for deployment.
- Implemented Flutter sign-in, registration, account and company management, model-driven reporting wizard, risk and SHAP visualization, history and comparison, financial analytics, and research transparency. CI definitions cover Python, Flutter, and container image builds.
- Created and validated both Docker Compose definitions with Compose v2.40.3. Added Nginx development and HTTPS production configurations, data retention controls, backup and restore instructions, system design diagrams, API documentation and a user manual.

## Research results

The selected Polish one-year random forest uses seven statement-calculable ratios, nine mandatory account values, sigmoid calibration and a cutoff of 0.114894. On 1,175 untouched records with 72 positives, AP was 0.3482 (stratified bootstrap 95% interval 0.2640–0.4697), ROC AUC 0.8264, recall 0.6250, precision 0.2903 and Brier score 0.04763. On 1,172 mutually eligible holdout records, AP was 0.3508 for the forest and 0.2846 for Altman Z-double-prime. Full-feature LightGBM AP was 0.7660 for Poland and 0.4171 for Taiwan. Its full financial predictors are ineligible for serving. Some logistic and L1 fits reported convergence warnings. The experiment logs and model card explain the practical interpretation.

- [Experiment results](research/RESULTS.md)
- [Model card](research/MODEL_CARD.md)

## Verification

- Python lock validation and Ruff lint passed. All 11 Python tests passed, including format checks for PDF, Excel and CSV.
- PostgreSQL 16.16 migrations applied and rolled back successfully in a dedicated database. Four backend acceptance tests passed, including authentication, token rotation, tenant isolation, document review, live-model inference, SHAP, assessment history and PDF output.
- Inspected both rendered pages of a report generated with a fictional statement. The chart, tables, pagination and footer rendered legibly.
- Flutter analyzer, three widget tests, and the self-contained web release build passed. The final Chrome integration test passed from registration through live-model inference, SHAP, PDF download, history, and rendering the actual research results.
- Both Compose configurations passed config validation. The backend Docker image built on a disposable WSL Docker engine. The Linux container loaded the checksummed artifact, produced a real score and SHAP explanation, and extracted an account value from a fictional scanned PDF using its isolated OCR worker. The frontend Docker image built from the pinned Flutter web toolchain. An Nginx smoke test confirmed configuration validity and the presence of compiled Flutter assets. The Docker engines ran with disposable local storage and were stopped after verification.

## Resume and operate

Use the commands in [README](../README.md) and the [deployment guide](deployment/DEPLOYMENT.md). The root checkout contains uv.lock and frontend/pubspec.lock. Windows verification used Python 3.12.12 and Flutter 3.38.7 in ignored workspace directories. On this host, Windows browser and Python integration runners need permission to use loopback sockets. For PostgreSQL tests, point SME_TEST_DATABASE_URL at a disposable database because the tests apply and roll back the migrations.

Verification covered both deployment definitions, separate Docker image builds, container smoke tests, and the complete browser and API journey on isolated host services. Production hosting, DNS, trusted TLS certificates, managed secrets, independent security review, and representative Egyptian SME validation remain operational and research requirements.





## Local deployment

The Flutter release and FastAPI currently share http://127.0.0.1:8080 on this workstation. A dedicated persistent PostgreSQL instance listens on loopback port 55433. Alembic upgraded the local database and the application loaded the checked model. An independent HTTP check confirmed the Flutter page and JavaScript, the published OpenAPI schema, model readiness, and a 401 response for unauthenticated company access.

The machine-local restart script is local/deployment/start.ps1. Run it from PowerShell after a workstation restart. Its database and generated credentials are in the ignored local/deployment directory. The service binds only to loopback.

The local/deployment/sme-platform-deploy.tar.gz bundle contains the public-host deployment files, model and research metrics. It excludes the workstation databases, credentials and source training CSVs. Public HTTPS deployment is pending a selected and authorized cloud host and hostname.

### Browser startup fix and zero-cost deployment option

The Windows local server registered JavaScript as text/plain and the browser correctly blocked execution. The launcher now serves JavaScript and WebAssembly with explicit MIME types via backend/local_web.py while preserving nosniff. Reloaded the original in-app browser tab and visually verified the sign-in form. The backend confirmed successful Flutter bootstrap, JavaScript, WASM and font delivery.

Prepared local/deployment/sme-platform-free-hosting.tar.gz with the deployed Flutter release, a prebuilt Nginx image definition and a Compose overlay. Verified static artifact hashes and the extracted Compose configuration. See deployment/FREE_HOSTING.md for the Oracle Always Free VM path. The cloud account and the student domain DNS details are still needed for public deployment.

### BaseeraAI public deployment

The deployment hostname is baseeraai.tech. Public DNS resolves its authoritative nameservers, but the hostname currently has no A, AAAA, or CNAME answer. The Oracle Free Tier account is available per the project owner. VM access and a public IP have yet to be confirmed. Use the prebuilt deployment bundle and the production HTTPS overlay after gaining authorized access. Set CORS_ORIGINS to the JSON list containing https://baseeraai.tech, provision a trusted certificate for that hostname, and verify the live site and /api/v1/health/ready.

Oracle Console inspection in Saudi Arabia West (Jeddah) found no compute instances in the root compartment. The draft named baseeraai uses Canonical Ubuntu 24.04 Minimal aarch64 and the Always Free-eligible VM.Standard.A1.Flex shape with 1 OCPU and 6 GB memory. The estimate shows EUR 1.85 per month for the boot volume before tier pricing. Verify that the boot volume qualifies for the unused 200 GB Always Free home-region allowance before launching. Automatic browser review blocked entering the networking step controls because reopening the Oracle origin might reset the draft. The draft is preserved for handoff. No VM, public IP, or DNS record was created.

The project owner authorized resuming the Oracle draft. Configured baseeraai-vcn, the baseeraai-public subnet (10.0.0.0/24), and a dedicated workspace-local SSH public key in the launch review. The console shows a default 46.6 GB boot volume with encryption and no attached block volumes. The review currently has no public IPv4 address; if the VM is created, add an ephemeral address to its primary VNIC and confirm internet routing and ingress rules. The launch review is preserved. No VM or DNS record has been created. The private key is excluded from version control under local/deployment/ssh.

On December 6, 2026, verified unused home-region block storage capacity and launched the Always Free-eligible `baseeraai` ARM64 VM in Jeddah. The VM is running with 1 OCPU, 6 GB memory and the encrypted boot volume. The dedicated public subnet routes to its internet gateway. The VM has ephemeral public IPv4 `141.147.143.146`. The Oracle security list allows public TCP 80 and 443 and limits TCP 22 to the deployment workstation's public IPv4. PostgreSQL has no public port. SSH to the Ubuntu account passed with the dedicated key. Docker Compose v5.8.1 and Certbot 2.9.0 are installed. The copied release archive matched SHA-256 `d621efaaaff11f3ae898b5202489bddc5533a7bc4ea3d82d1a7a59fd2e1fd463` and was extracted to `/home/ubuntu/sme-platform`.

The owner identified the Namify dashboard at `https://namify.get.tech/dashboard/manage-domain`. The in-app browser reached the Namify sign-in page. After the owner signs in, inspect existing records, confirm the intended change, set the apex A record to `141.147.143.146`, and verify public DNS. Provision trusted TLS and renewal, start the production Compose overlay, and verify the public HTTPS site, Flutter bootstrap, API readiness and HTTP redirect. Keep the service bound to loopback until TLS is configured.

The release images built on Oracle ARM64. The PostgreSQL health check passed, the migration container exited successfully, and the frontend and backend started. The loopback-only request to `/api/v1/health/ready` returned `ready` for `pl-1y-forest-1.0-271c8dba`. Namify showed no existing A records and the new apex address was prepared for the owner's confirmation.

The production Nginx configuration and Compose overlay share an ACME webroot through `./acme`. Both files were copied over the verified release on the VM and the merged Compose definitions passed validation. The temporary `baseeraai-acme-bootstrap` container serves only the challenge directory on port 80. A probe passed from the workstation using `curl --resolve`, and the root path returned 503. The probe was removed after the check. Certbot's timer is enabled, and `/etc/letsencrypt/renewal-hooks/deploy/baseeraai` passed shell syntax validation. The hook installs renewed certificate files into `certs` and reloads Nginx.

After DNS resolves to the VM, from `/home/ubuntu/sme-platform` run `sudo certbot certonly --webroot -w /home/ubuntu/sme-platform/acme --non-interactive --agree-tos --register-unsafely-without-email -d baseeraai.tech`. Install `fullchain.pem` and `privkey.pem` from `/etc/letsencrypt/live/baseeraai.tech` into `certs` with modes 0644 and 0600. Stop `baseeraai-acme-bootstrap` to free port 80. Start the app with `sudo docker compose -f docker-compose.yml -f docker-compose.prod.yml -f docker-compose.release.yml up -d --wait --wait-timeout 180`, then check public HTTPS, the HTTP redirect, the model readiness endpoint, and `sudo certbot renew --dry-run`.

The owner approved saving the DNS address. Namify confirmed an A record with a blank host (the apex), value `141.147.143.146` and automatic TTL. Immediately after saving, the four authoritative nameservers and Google and Cloudflare's public resolvers still returned no A answer. Wait for the existing nameservers to publish the record before requesting the certificate.

All four authoritative nameservers published the address, and the workstation resolved it normally. Let's Encrypt issued the trusted certificate with expiry `2027-03-06`. The temporary challenge container was stopped and the production overlays started. External checks verified HTTP 308 to HTTPS, HTTP 200 for the page and correctly typed Flutter bootstrap JavaScript, a ready API with the trained model, and HTTP 401 on unauthenticated company access. The browser rendered the sign-in screen after fetching the initial Flutter runtime. Compose reports the backend and PostgreSQL healthy and only publishes the Nginx web ports. Certbot's timer is active.

Operate the live deployment from `/home/ubuntu/sme-platform`. Keep the production and prebuilt overlays enabled for every release. Verify any replacement public IP in Namify before updating the host. The live site is `https://baseeraai.tech/`. Namify showed the student domain expires December 6, 2027 and automatic domain renewal is disabled. The domain registration and the TLS certificate have independent renewal schedules.

`sudo certbot renew --dry-run --run-deploy-hooks` succeeded and the deploy hook reloaded Nginx. The pinned Flutter release build passed with a Cupertino Icons font warning. The production server was updated with the generated loading page and gzip for static JavaScript and WebAssembly. Compared with the initial 2,972,403-byte JavaScript and 5,708,955-byte CanvasKit downloads, compressed responses transferred 1,041,901 and 2,438,531 bytes with the correct MIME types. The live browser displayed “Loading BaseeraAI…” and then rendered the sign-in form. The public readiness check still reported the same trained model. The original archive checksum above identifies the initial release. The final deployment also uses the current `docker-compose.prod.yml`, `infrastructure/nginx/prod.conf`, and the `index.html` generated from `frontend/web/index.html`.


## Follow-up hardening — December 2026

- Annual reporting-period length is now enforced by the Pydantic request model (350–380 days), so incomplete periods are rejected before a financial-period row can be persisted. Unit and API regression tests cover the boundary and the no-persistence behavior.
- Assessment snapshots now preserve the validation outcome and the serving model provenance (version, algorithm, dataset, horizon, target, calibration and feature list). The history endpoint returns those snapshots and SHAP explanations for comparison views.
- The Flutter assessment wizard and result page surface validation and model provenance. Existing historical assessments remain readable when the new provenance fields are absent.
- History comparison now orders the selected assessments chronologically and, when the model version, currency and reporting basis match, shows score/category, financial-ratio and SHAP-contribution deltas. Incompatible comparisons show a warning and suppress numeric deltas.
- Research rendering now handles missing selected models, empty comparison sets and missing chart points without indexing invalid lists. Widget coverage was added for the empty research state and common viewport widths (360–1920 px).

**Verification status:** These follow-up changes have not yet been executed in a local locked Python/Flutter environment. The existing CI workflow should be used to verify Ruff, pytest, Flutter analysis/widget tests, web release build and Docker builds before merging. The browser integration journey and visual responsive/dark-mode review remain separate acceptance checks. Figma parity could not be updated because the previously supplied Figma file was inaccessible to the connected account.
