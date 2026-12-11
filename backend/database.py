"""Relational persistence for company-scoped records and immutable assessments."""

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///local/sme.sqlite"
    jwt_secret: str = ""
    cookie_secure: bool = True
    cors_origins: list[str] = []
    model_directory: str = "ml/artifacts"
    research_directory: str = "ml/results"
    ocr_enabled: bool = False
    document_retention_days: int = Field(0, ge=0, le=90)


def now():
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Identified:
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class User(Identified, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(254), unique=True)
    name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(24), default="user")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Refresh(Identified, Base):
    __tablename__ = "refresh_sessions"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    digest: Mapped[str] = mapped_column(String(64), unique=True)
    expires: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)


class Company(Identified, Base):
    __tablename__ = "companies"
    name: Mapped[str] = mapped_column(String(160))
    industry: Mapped[str] = mapped_column(String(100))
    country: Mapped[str] = mapped_column(String(2))
    currency: Mapped[str] = mapped_column(String(3))
    size: Mapped[str] = mapped_column(String(32))
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Membership(Base):
    __tablename__ = "memberships"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), primary_key=True)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    role: Mapped[str] = mapped_column(String(24))
    permissions: Mapped[list] = mapped_column(JSON, default=list)


class Period(Identified, Base):
    __tablename__ = "financial_periods"
    __table_args__ = (UniqueConstraint("company_id", "period_start", "period_end", "basis"),)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"), index=True)
    period_start: Mapped[str] = mapped_column(String(10))
    period_end: Mapped[str] = mapped_column(String(10))
    reporting_date: Mapped[str] = mapped_column(String(10))
    currency: Mapped[str] = mapped_column(String(3))
    unit_multiplier: Mapped[int]
    basis: Mapped[str] = mapped_column(String(24))


class Document(Identified, Base):
    __tablename__ = "documents"
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"), index=True)
    filename: Mapped[str] = mapped_column(String(180))
    digest: Mapped[str] = mapped_column(String(64))
    byte_count: Mapped[int]
    extraction: Mapped[dict] = mapped_column(JSON)
    original: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    confirmed: Mapped[bool] = mapped_column(Boolean, default=False)


class Statement(Identified, Base):
    __tablename__ = "financial_statements"
    period_id: Mapped[str] = mapped_column(ForeignKey("financial_periods.id"), index=True)
    document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id", ondelete="SET NULL"))
    values: Mapped[dict] = mapped_column(JSON)
    confirmed: Mapped[bool] = mapped_column(Boolean)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id: Mapped[str] = mapped_column(String(120), primary_key=True)
    manifest: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Assessment(Identified, Base):
    __tablename__ = "assessments"
    __table_args__ = (Index("ix_assessment_company_date", "company_id", "created_at"),)
    company_id: Mapped[str] = mapped_column(ForeignKey("companies.id"))
    statement_id: Mapped[str] = mapped_column(ForeignKey("financial_statements.id"))
    model_id: Mapped[str] = mapped_column(ForeignKey("model_versions.id"))
    category: Mapped[str] = mapped_column(String(12))
    score: Mapped[float]
    snapshot: Mapped[dict] = mapped_column(JSON)
    explanation: Mapped[dict] = mapped_column(JSON)


class Audit(Identified, Base):
    __tablename__ = "audit_events"
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), index=True)
    company_id: Mapped[str | None] = mapped_column(ForeignKey("companies.id"), index=True)
    action: Mapped[str] = mapped_column(String(50))
    details: Mapped[dict] = mapped_column(JSON, default=dict)


class Rate(Base):
    __tablename__ = "rate_windows"
    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    window: Mapped[int] = mapped_column(primary_key=True, index=True)
    count: Mapped[int]


def database(url):
    engine = create_engine(url, pool_pre_ping=True)
    if engine.dialect.name == "sqlite":
        from sqlalchemy import event

        @event.listens_for(engine, "connect")
        def connect(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")

    return engine, sessionmaker(engine, expire_on_commit=False)
