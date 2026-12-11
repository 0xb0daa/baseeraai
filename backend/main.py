"""Versioned HTTP API for company financial assessments."""

import hashlib
import json
import logging
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import date, timedelta
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, Request, Response, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete, func, select, text, update
from sqlalchemy.exc import IntegrityError

from backend import auth
from backend.database import (
    Assessment,
    Audit,
    Company,
    Document,
    Membership,
    ModelVersion,
    Period,
    Refresh,
    Settings,
    Statement,
    User,
    database,
    now,
)
from backend.documents import EXTENSIONS, LIMIT, template
from backend.finance import ReportingPeriod, StatementInput, validate
from backend.inference import predict, registry
from backend.reports import make_pdf
from backend.schemas import (
    AccountUpdate,
    AssessmentRequest,
    CompanyInput,
    CompanyPatch,
    Credentials,
    Registration,
)
from shared.features import schema

LOG = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)
api = APIRouter(prefix="/api/v1")


def get_db(request: Request):
    with request.app.state.sessions() as db:
        yield db


DB = Annotated[object, Depends(get_db)]


def current_user(
    request: Request,
    db: DB,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
):
    if not credentials:
        raise HTTPException(401, "Sign in to continue.")
    ident = auth.user_id(credentials.credentials, request.app.state.config)
    user = db.get(User, ident)
    if not user or not user.active:
        raise HTTPException(401, "Sign in to continue.")
    return user


Actor = Annotated[User, Depends(current_user)]


def administrator(actor: Actor):
    if actor.role != "admin":
        raise HTTPException(403, "Administrator access is required.")
    return actor


Admin = Annotated[User, Depends(administrator)]


def event(db, action, actor=None, company=None, **details):
    db.add(
        Audit(
            action=action,
            user_id=actor.id if actor else None,
            company_id=company.id if company else None,
            details=details,
        )
    )


def commit(db):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A conflicting record already exists.") from None


def owned(db, actor, company_id, *, write=False):
    company = db.get(Company, company_id)
    member = db.get(Membership, (actor.id, company_id)) if company else None
    if company is None or company.deleted or member is None:
        raise HTTPException(404, "Company record not found.")
    if write and member.role not in ("owner", "analyst"):
        raise HTTPException(403, "This company role cannot make changes.")
    return company


def resource(db, actor, model, ident, *, write=False):
    obj = db.get(model, ident)
    if obj is None:
        raise HTTPException(404, "Record not found.")
    parent = db.get(Period, obj.period_id) if isinstance(obj, Statement) else obj
    owned(db, actor, parent.company_id, write=write)
    return obj


def fields(entity, names):
    return {key: getattr(entity, key) for key in names.split()}


def user_view(user):
    return fields(user, "id name email role created_at")


def company_view(company):
    return fields(company, "id name industry country currency size created_at updated_at")


def period_view(period):
    return fields(
        period,
        "id company_id period_start period_end reporting_date currency unit_multiplier basis",
    )


def statement_view(statement):
    return fields(statement, "id period_id values confirmed document_id created_at updated_at")


def assessment_view(assessment, detail=False):
    view = fields(assessment, "id statement_id company_id model_id category score created_at")
    view["period"] = assessment.snapshot["period"]
    if detail:
        view.update(snapshot=assessment.snapshot, explanation=assessment.explanation)
    return view


def active(request, db):
    ident = db.scalar(
        select(ModelVersion.id).where(ModelVersion.active).order_by(ModelVersion.created_at.desc())
    )
    registered = request.app.state.models.get(ident)
    if not registered:
        raise HTTPException(503, "Prediction is unavailable. No compatible active model is loaded.")
    return registered


def binary(payload, media, filename):
    return Response(
        payload,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def same_origin(request):
    auth.check_origin(request, request.app.state.config)


def limit(request, scope, maximum):
    return auth.rate_limit(
        request.app.state.sessions,
        request.app.state.config.jwt_secret,
        scope,
        request.client.host if request.client else "unknown",
        maximum,
    )


@api.post("/auth/register", status_code=201)
def register(payload: Registration, request: Request, db: DB):
    same_origin(request)
    limit(request, "register", 6)
    user = User(
        name=payload.name,
        email=payload.email.lower(),
        password_hash=auth.HASHER.hash(payload.password),
    )
    db.add(user)
    commit(db)
    return user_view(user)


@api.post("/auth/login")
def login(payload: Credentials, request: Request, response: Response, db: DB):
    same_origin(request)
    limit(request, "login", 12)
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    verified = auth.verify_password(
        payload.password, user.password_hash if user else auth.DUMMY_HASH
    )
    if not verified or not user or not user.active:
        raise HTTPException(401, "Invalid email or password.")
    if auth.HASHER.check_needs_rehash(user.password_hash):
        user.password_hash = auth.HASHER.hash(payload.password)
    event(db, "login", user)
    result = auth.issue(db, response, user, request.app.state.config)
    commit(db)
    return result


@api.post("/auth/refresh")
def refresh(request: Request, response: Response, db: DB):
    same_origin(request)
    limit(request, "refresh", 40)
    token = request.cookies.get("sme_session", "")
    ident = db.execute(
        update(Refresh)
        .where(
            Refresh.digest == auth.digest(token),
            Refresh.revoked.is_(False),
            Refresh.expires > now(),
        )
        .values(revoked=True)
        .returning(Refresh.user_id)
    ).scalar_one_or_none()
    user = db.get(User, ident) if ident else None
    if not user or not user.active:
        db.rollback()
        raise HTTPException(401, "The session expired. Sign in again.")
    result = auth.issue(db, response, user, request.app.state.config)
    commit(db)
    return result


@api.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: DB):
    same_origin(request)
    if token := request.cookies.get("sme_session"):
        db.execute(update(Refresh).where(Refresh.digest == auth.digest(token)).values(revoked=True))
        commit(db)
    response.delete_cookie(
        "sme_session",
        path=auth.COOKIE_PATH,
        secure=request.app.state.config.cookie_secure,
        httponly=True,
        samesite="strict",
    )


@api.get("/auth/me")
def me(actor: Actor):
    return user_view(actor)


@api.patch("/auth/me")
def update_me(payload: AccountUpdate, actor: Actor, db: DB):
    actor.name = payload.name
    commit(db)
    return user_view(actor)


@api.get("/companies")
def companies(
    actor: Actor, db: DB, offset: int = Query(0, ge=0), size: int = Query(50, ge=1, le=100)
):
    query = (
        select(Company)
        .join(Membership)
        .where(Membership.user_id == actor.id, Company.deleted.is_(False))
    )
    return [
        company_view(c)
        for c in db.scalars(query.order_by(Company.name, Company.id).offset(offset).limit(size))
    ]


@api.post("/companies", status_code=201)
def create_company(payload: CompanyInput, actor: Actor, db: DB):
    company = Company(**payload.model_dump())
    db.add(company)
    db.flush()
    db.add(Membership(user_id=actor.id, company_id=company.id, role="owner"))
    event(db, "company_created", actor, company)
    commit(db)
    return company_view(company)


@api.get("/companies/{company_id}")
def company(company_id: str, actor: Actor, db: DB):
    return company_view(owned(db, actor, company_id))


@api.patch("/companies/{company_id}")
def edit_company(company_id: str, payload: CompanyPatch, actor: Actor, db: DB):
    company = owned(db, actor, company_id, write=True)
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(company, key, value)
    event(db, "company_updated", actor, company)
    commit(db)
    return company_view(company)


@api.delete("/companies/{company_id}", status_code=204)
def delete_company(company_id: str, actor: Actor, db: DB):
    company = owned(db, actor, company_id)
    if db.get(Membership, (actor.id, company.id)).role != "owner":
        raise HTTPException(403, "Only an owner can remove the company.")
    company.deleted = True
    db.execute(delete(Document).where(Document.company_id == company.id))
    event(db, "company_archived", actor, company)
    commit(db)


@api.get("/companies/{company_id}/financial-periods")
def periods(
    company_id: str,
    actor: Actor,
    db: DB,
    offset: int = Query(0, ge=0),
    size: int = Query(50, ge=1, le=100),
):
    owned(db, actor, company_id)
    query = (
        select(Period)
        .where(Period.company_id == company_id)
        .order_by(Period.period_end.desc(), Period.id)
    )
    return [period_view(row) for row in db.scalars(query.offset(offset).limit(size))]


@api.post("/companies/{company_id}/financial-periods", status_code=201)
def create_period(company_id: str, payload: ReportingPeriod, actor: Actor, db: DB):
    company = owned(db, actor, company_id, write=True)
    values = payload.model_dump(mode="json")
    existing = db.scalar(
        select(Period).where(
            Period.company_id == company_id,
            Period.period_start == values["period_start"],
            Period.period_end == values["period_end"],
            Period.basis == values["basis"],
        )
    )
    if existing:
        if any(getattr(existing, key) != value for key, value in values.items()):
            raise HTTPException(
                409, "This period already exists with different reporting metadata."
            )
        return period_view(existing)
    period = Period(company_id=company_id, **values)
    db.add(period)
    event(db, "period_created", actor, company)
    commit(db)
    return period_view(period)


@api.get("/financial-periods/{period_id}")
def get_period(period_id: str, actor: Actor, db: DB):
    period = resource(db, actor, Period, period_id)
    statements = db.scalars(
        select(Statement)
        .where(Statement.period_id == period.id)
        .order_by(Statement.created_at.desc())
        .limit(100)
    )
    return period_view(period) | {
        "statements": [statement_view(statement) for statement in statements]
    }


def statement_data(db, actor, period, payload, document_id):
    if payload.currency != period.currency:
        raise HTTPException(422, "Use a single currency matching the reporting period.")
    if document_id:
        document = resource(db, actor, Document, document_id, write=True)
        if document.company_id != period.company_id or not document.confirmed:
            raise HTTPException(422, "Confirm an upload belonging to this company first.")
    return {"values": payload.values, "confirmed": True, "document_id": document_id}


@api.post("/financial-periods/{period_id}/statements", status_code=201)
def create_statement(period_id: str, payload: StatementInput, actor: Actor, db: DB):
    period = resource(db, actor, Period, period_id, write=True)
    row = Statement(
        period_id=period.id, **statement_data(db, actor, period, payload, payload.document_id)
    )
    db.add(row)
    event(db, "statement_confirmed", actor, db.get(Company, period.company_id))
    commit(db)
    return statement_view(row)


@api.patch("/statements/{statement_id}")
def edit_statement(statement_id: str, payload: StatementInput, actor: Actor, db: DB):
    row = resource(db, actor, Statement, statement_id, write=True)
    period = db.get(Period, row.period_id)
    source = payload.document_id or row.document_id
    for key, value in statement_data(db, actor, period, payload, source).items():
        setattr(row, key, value)
    event(db, "statement_updated", actor, db.get(Company, period.company_id))
    commit(db)
    return statement_view(row)


@api.post("/statements/{statement_id}/validate")
def validate_statement(statement_id: str, request: Request, actor: Actor, db: DB):
    row = resource(db, actor, Statement, statement_id)
    _, artifact = active(request, db)
    result = validate(row.values, db.get(Period, row.period_id), artifact["features"])
    return result | {"valid": not result["errors"], "model_version": artifact["version"]}


@api.get("/financial-input-schema")
@api.get("/model/schema")
def financial_schema(request: Request, actor: Actor, db: DB):
    _, artifact = active(request, db)
    return schema(artifact["features"]) | {"model_version": artifact["version"]}


@api.get("/financial-template")
def get_template(request: Request, actor: Actor, db: DB):
    _, artifact = active(request, db)
    return binary(
        template(artifact["features"]),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "financial-template.xlsx",
    )


@api.post("/companies/{company_id}/documents", status_code=201)
def upload(company_id: str, request: Request, file: UploadFile, actor: Actor, db: DB):
    company = owned(db, actor, company_id, write=True)
    limit(request, "upload", 15)
    name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1][:180]
    try:
        content = file.file.read(LIMIT + 1)
    finally:
        file.file.close()
    if Path(name).suffix.lower() not in EXTENSIONS or not 0 < len(content) <= LIMIT:
        raise HTTPException(422, "Use a nonempty PDF, XLSX or UTF-8 CSV of at most 8 MiB.")
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "backend.document_worker",
                Path(name).suffix.lower(),
                str(int(request.app.state.config.ocr_enabled)),
            ],
            input=content,
            capture_output=True,
            timeout=25,
            check=False,
        )
        if result.returncode:
            raise ValueError
        extracted = json.loads(result.stdout)
    except (subprocess.TimeoutExpired, ValueError):
        raise HTTPException(
            422, "This document could not be read within the format and resource limits."
        ) from None
    retention = request.app.state.config.document_retention_days
    row = Document(
        company_id=company.id,
        filename=name,
        digest=hashlib.sha256(content).hexdigest(),
        byte_count=len(content),
        extraction=extracted,
        original=content if retention else None,
        expires_at=now() + timedelta(days=retention) if retention else None,
    )
    db.add(row)
    event(db, "document_extracted", actor, company)
    commit(db)
    return fields(row, "id filename byte_count confirmed created_at") | {
        "extraction": row.extraction
    }


@api.get("/documents/{document_id}")
def get_document(document_id: str, actor: Actor, db: DB):
    return fields(
        resource(db, actor, Document, document_id), "id filename byte_count confirmed created_at"
    )


@api.get("/documents/{document_id}/extraction")
def extraction(document_id: str, actor: Actor, db: DB):
    return resource(db, actor, Document, document_id).extraction


@api.post("/documents/{document_id}/confirm", status_code=204)
def confirm_document(document_id: str, actor: Actor, db: DB):
    row = resource(db, actor, Document, document_id, write=True)
    row.confirmed = True
    event(db, "document_reviewed", actor, db.get(Company, row.company_id))
    commit(db)


@api.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: str, actor: Actor, db: DB):
    row = resource(db, actor, Document, document_id, write=True)
    event(db, "document_deleted", actor, db.get(Company, row.company_id))
    db.delete(row)
    commit(db)


@api.post("/companies/{company_id}/assessments", status_code=201)
def assess(company_id: str, payload: AssessmentRequest, request: Request, actor: Actor, db: DB):
    company = owned(db, actor, company_id, write=True)
    limit(request, "assess", 25)
    row = resource(db, actor, Statement, payload.statement_id)
    period = db.get(Period, row.period_id)
    if period.company_id != company.id or not row.confirmed:
        raise HTTPException(404, "Confirmed statement not found for this company.")
    manifest, artifact = active(request, db)
    if payload.model_version and payload.model_version != artifact["version"]:
        raise HTTPException(409, "The active model changed. Revalidate the financial statement.")
    checked = validate(row.values, period, artifact["features"])
    if checked["errors"]:
        raise HTTPException(
            422,
            {"message": "Resolve the financial validation errors.", "errors": checked["errors"]},
        )
    try:
        prediction = predict(artifact, checked, company.industry)
    except Exception:
        LOG.exception("Assessment inference failed")
        raise HTTPException(503, "The model could not evaluate this statement.") from None
    history = db.scalar(
        select(Assessment)
        .join(Statement)
        .join(Period)
        .where(
            Assessment.company_id == company.id,
            Period.period_end < period.period_end,
            Period.currency == period.currency,
            Period.basis == period.basis,
        )
        .order_by(Period.period_end.desc(), Assessment.created_at.desc())
        .limit(1)
    )
    explanation = prediction.pop("explanation")
    snapshot = {
        **prediction,
        "company": company_view(company),
        "period": period_view(period),
        "values": row.values,
        "normalized": checked["normalized"],
        "validation": {
            "valid": True,
            "errors": [],
            "warnings": checked["warnings"],
            "model_version": artifact["version"],
        },
        "model": {
            "version": artifact["version"],
            "algorithm": manifest.get("algorithm"),
            "dataset": manifest.get("dataset"),
            "horizon_years": manifest.get("horizon"),
            "target": manifest.get("target"),
            "calibration": manifest.get("calibration"),
            "features": manifest.get("features", []),
        },
        "previous": {
            "period_end": history.snapshot["period"]["period_end"],
            "score": history.score,
            "model_id": history.model_id,
        }
        if history
        else None,
    }
    result = Assessment(
        company_id=company.id,
        statement_id=row.id,
        model_id=artifact["version"],
        category=prediction["category"],
        score=prediction["score"],
        snapshot=jsonable_encoder(snapshot),
        explanation=explanation,
    )
    db.add(result)
    event(db, "assessment_created", actor, company, model=artifact["version"])
    commit(db)
    return assessment_view(result, True)


@api.get("/companies/{company_id}/assessments")
def history(
    company_id: str,
    actor: Actor,
    db: DB,
    offset: int = Query(0, ge=0),
    size: int = Query(20, ge=1, le=100),
    category: Literal["higher", "lower"] | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
):
    owned(db, actor, company_id)
    query = (
        select(Assessment).join(Statement).join(Period).where(Assessment.company_id == company_id)
    )
    if category:
        query = query.where(Assessment.category == category)
    if from_date and to_date and from_date > to_date:
        raise HTTPException(422, "The start date must be before the end date.")
    if from_date:
        query = query.where(Period.period_end >= from_date.isoformat())
    if to_date:
        query = query.where(Period.period_end <= to_date.isoformat())
    count = db.scalar(select(func.count()).select_from(query.subquery()))
    rows = db.scalars(
        query.order_by(Assessment.created_at.desc(), Assessment.id).offset(offset).limit(size)
    )
    return {
        "items": [assessment_view(row, True) for row in rows],
        "total": count,
        "offset": offset,
        "size": size,
    }


@api.get("/assessments/{assessment_id}")
def get_assessment(assessment_id: str, actor: Actor, db: DB):
    return assessment_view(resource(db, actor, Assessment, assessment_id), True)


@api.get("/assessments/{assessment_id}/explanation")
def get_explanation(assessment_id: str, actor: Actor, db: DB):
    return resource(db, actor, Assessment, assessment_id).explanation


@api.get("/assessments/{assessment_id}/report")
def report(assessment_id: str, actor: Actor, db: DB):
    row = resource(db, actor, Assessment, assessment_id)
    event(db, "report_downloaded", actor, db.get(Company, row.company_id))
    commit(db)
    return binary(make_pdf(row), "application/pdf", "financial-assessment.pdf")


def recent(db, company_id, limit_count):
    query = (
        select(Assessment)
        .where(Assessment.company_id == company_id)
        .order_by(Assessment.created_at.desc(), Assessment.id)
        .limit(limit_count)
    )
    return list(db.scalars(query))


def trend_points(db, company_id):
    periods = {}
    for row in recent(db, company_id, 250):
        period = row.snapshot["period"]
        periods.setdefault((period["period_end"], period["basis"], period["currency"]), row)
    return sorted(periods.values(), key=lambda row: row.snapshot["period"]["period_end"])


@api.get("/companies/{company_id}/dashboard")
def dashboard(company_id: str, request: Request, actor: Actor, db: DB):
    company = owned(db, actor, company_id)
    rows = recent(db, company.id, 5)
    try:
        manifest, _ = active(request, db)
    except HTTPException:
        manifest = None
    return {
        "company": company_view(company),
        "latest": assessment_view(rows[0], True) if rows else None,
        "recent": [assessment_view(row) for row in rows],
        "active_model": manifest["version"] if manifest else None,
    }


@api.get("/companies/{company_id}/financial-trends")
def trends(company_id: str, actor: Actor, db: DB):
    owned(db, actor, company_id)
    return [
        dict(
            period=row.snapshot["period"],
            values=row.snapshot["normalized"],
            ratios=row.snapshot["ratios"],
        )
        for row in trend_points(db, company_id)
    ]


@api.get("/companies/{company_id}/risk-history")
def risk_history(company_id: str, actor: Actor, db: DB):
    owned(db, actor, company_id)
    return [assessment_view(row) for row in trend_points(db, company_id)]


@api.get("/model/info")
def model_info(request: Request, actor: Actor, db: DB):
    manifest, _ = active(request, db)
    return manifest


def research(request, name):
    path = Path(request.app.state.config.research_directory) / name
    if not path.is_file():
        raise HTTPException(503, "Research results are unavailable.")
    return json.loads(path.read_text(encoding="utf-8"))


@api.get("/model/metrics")
def model_metrics(request: Request, actor: Actor):
    experiments = research(request, "experiments.json")
    inventory = research(request, "dataset_inventory.json")
    return experiments | {
        "datasets": [
            fields_from_dict(row, "path country horizon rows predictors positive")
            for row in inventory
        ]
    }


def fields_from_dict(row, names):
    return {key: row[key] for key in names.split()}


@api.get("/admin/experiments")
def experiments(request: Request, actor: Admin):
    return research(request, "experiments.json")


@api.get("/admin/models")
def models(request: Request, actor: Admin, db: DB):
    return [
        {"manifest": manifest, "active": bool((row := db.get(ModelVersion, ident)) and row.active)}
        for ident, (manifest, _) in request.app.state.models.items()
    ]


@api.get("/admin/models/{model_id}")
def model_detail(model_id: str, request: Request, actor: Admin, db: DB):
    row = db.get(ModelVersion, model_id)
    if not row or model_id not in request.app.state.models:
        raise HTTPException(404, "Model not found.")
    return {"manifest": row.manifest, "active": row.active}


@api.post("/admin/models/{model_id}/activate")
def activate(model_id: str, request: Request, actor: Admin, db: DB):
    if model_id not in request.app.state.models:
        raise HTTPException(404, "Compatible model not found.")
    rows = list(db.scalars(select(ModelVersion).order_by(ModelVersion.id).with_for_update()))
    for row in rows:
        row.active = row.id == model_id
    event(db, "model_activated", actor, model=model_id)
    commit(db)
    return {"active": model_id}


@api.get("/admin/audit-events")
def audit_events(
    actor: Admin, db: DB, offset: int = Query(0, ge=0), size: int = Query(50, ge=1, le=100)
):
    return [
        fields(row, "id user_id company_id action created_at details")
        for row in db.scalars(
            select(Audit).order_by(Audit.created_at.desc(), Audit.id).offset(offset).limit(size)
        )
    ]


@api.get("/health/live")
def live():
    return {"status": "live"}


@api.get("/health/ready")
def ready(request: Request, db: DB):
    try:
        db.execute(text("SELECT 1"))
        manifest, _ = active(request, db)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Database or migrations unavailable.") from None
    return {"status": "ready", "model": manifest["version"]}


def create_app(config=None):
    config = config or Settings()

    @asynccontextmanager
    async def lifespan(app):
        if len(config.jwt_secret.encode()) < 32:
            raise RuntimeError("Configure JWT_SECRET with at least 32 bytes.")
        app.state.config = config
        engine, app.state.sessions = database(config.database_url)
        app.state.models = registry(config.model_directory)
        try:
            if app.state.models:
                persist_registry(app.state.sessions, app.state.models)
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="SME Financial Distress API",
        version="1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    app.include_router(api)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def headers(request, call_next):
        length = request.headers.get("content-length", "0")
        if not length.isdecimal() or len(length) > 12 or int(length) > LIMIT + 65536:
            return JSONResponse({"detail": "Request exceeds the upload limit."}, 413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse(
            {
                "detail": [
                    {"loc": list(error["loc"]), "msg": error["msg"]} for error in exc.errors()
                ]
            },
            status_code=422,
        )

    return app


def persist_registry(sessions, items):
    with sessions.begin() as db:
        for ident, (manifest, _) in items.items():
            stored = db.get(ModelVersion, ident)
            if not stored:
                db.add(ModelVersion(id=ident, manifest=manifest, active=False))
            elif stored.manifest["sha256"] != manifest["sha256"]:
                raise RuntimeError(f"Model version {ident} refers to different artifact content.")
        db.flush()
        if not db.scalar(select(ModelVersion.id).where(ModelVersion.active)):
            ident = next(iter(items)) if len(items) == 1 else None
            if ident:
                db.get(ModelVersion, ident).active = True


app = create_app()
