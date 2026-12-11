# Explainable SME Financial Distress Prediction Platform

Graduation project for the Faculty of Computers and Information, Ain Shams University. The platform takes annual financial statements, evaluates a one-year bankruptcy risk model, and stores explainable assessments with downloadable reports.

## Start the platform

1. Install Python tooling with uv and Docker with Compose v2.24.4 or later.
2. Copy .env.example to .env. Set independent POSTGRES_PASSWORD and JWT_SECRET values and include the same URL-safe database password in DATABASE_URL.
3. Use the packaged model and research outputs in ml/artifacts and ml/results. To reproduce them from the supplied data, run the commands below.
4. Run `docker compose up --build` and open [the application](http://localhost:8080). Use [the application readiness endpoint](http://localhost:8080/api/v1/health/ready) to verify that PostgreSQL and the active model are available. FastAPI exposes [Swagger UI](http://localhost:8080/api/docs).

## Reproduce the research

```sh
uv sync --locked --group research --python 3.12
uv run --no-sync python -m ml.data
uv run --no-sync python -m ml.train --trials 5
uv run --no-sync python -m ml.figures
uv run --no-sync python -m ml.serving_eval
uv run --no-sync python -m ml.sensitivity
uv run --no-sync ruff check backend ml shared
uv run --no-sync pytest
```

Set SME_DATASET_DIR or pass --datasets to override dataset discovery. Generated data projections go to the ignored ml/results/cleaned directory. Training is independent of application startup.

The model estimates relative risk from historical Polish company data. Egyptian SME applicability has not been validated. The Taiwanese source is evaluated separately, and E03–E07 are recorded as infeasible because common transforms and outcome windows could not be verified.

- [Implementation status](docs/IMPLEMENTATION_STATUS.md)
- [Research and model documentation](docs/research/METHODOLOGY.md)
- [Architecture and API](docs/ARCHITECTURE.md)
- [Deployment and operations](docs/deployment/DEPLOYMENT.md)
- [User manual](docs/USER_GUIDE.md)


