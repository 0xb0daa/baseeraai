# Architecture and API

Flutter Web uses Material 3, Riverpod, GoRouter, Dio and fl_chart. Nginx serves compiled assets and forwards versioned JSON and file endpoints to FastAPI. A modular monolith runs the accounting rules, document extraction, model, SHAP, and reports locally. SQLAlchemy uses PostgreSQL in Compose and SQLite for isolated development and tests. Alembic controls schema changes.

```mermaid
erDiagram
    USER ||--o{ MEMBERSHIP : holds
    COMPANY ||--o{ MEMBERSHIP : grants
    USER ||--o{ REFRESH_SESSION : authenticates
    COMPANY ||--o{ FINANCIAL_PERIOD : reports
    FINANCIAL_PERIOD ||--o{ STATEMENT : includes
    COMPANY ||--o{ DOCUMENT : submits
    DOCUMENT o|--o{ STATEMENT : informs
    COMPANY ||--o{ ASSESSMENT : receives
    STATEMENT ||--o{ ASSESSMENT : assessed
    MODEL_VERSION ||--o{ ASSESSMENT : generates
    USER o|--o{ AUDIT_EVENT : acts
    COMPANY o|--o{ AUDIT_EVENT : scopes
```

```mermaid
sequenceDiagram
    participant U as Analyst
    participant F as Flutter
    participant A as FastAPI
    participant P as PostgreSQL
    participant M as Trusted model
    U->>F: Enter or review annual financial values
    F->>A: Confirm document and submit financial statement
    A->>P: Check membership and persist confirmed input
    F->>A: Validate statement
    A-->>F: Ratios, warnings and model version
    U->>F: Confirm assessment
    F->>A: Request assessment with model version
    A->>P: Read confirmed values and active model
    A->>M: Predict and explain compatible ratios
    A->>P: Store immutable snapshot and audit event
    A-->>F: Result with explanations
    F->>A: Request report
    A->>P: Retrieve authorized historical snapshot
    A-->>F: PDF attachment
```

The /api/v1 namespace covers /auth, /companies, /financial-periods, /statements, /documents, /assessments, /model, /admin and /health. Routes, payload schemas and constraints are exposed through OpenAPI at /api/openapi.json and Swagger UI at /api/docs. The web app keeps bearer tokens in memory and restores through a rotating HttpOnly cookie. Company owners and analysts can write within membership scope. Researchers can view aggregate experiment outputs, while model activation and audit queries require an administrator. Registered users start with the user role. Operators grant administrator access from the database through an authenticated administrative session.

A company deletion archives the company and removes extracted document records. Financial statements and assessment snapshots persist under the retention policy. Deleting a document clears its reference on statements. Assessment history joins the statement only to identify its immutable reporting period and preserves each assessed version's inputs, explanation, scores and benchmark as JSON fields. Database uniqueness prevents duplicate reporting periods and memberships.
