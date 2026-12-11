"""Application tests with real packaged inference and isolated persistence."""

import io
import os
from pathlib import Path

import pymupdf
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from backend.database import Settings
from backend.main import create_app
from shared.features import required

PASSWORD = "isolated-testing-pass"
PERIOD = {
    "period_start": "2025-01-01",
    "period_end": "2025-12-31",
    "reporting_date": "2026-01-12",
    "currency": "EGP",
    "unit_multiplier": 1000,
    "basis": "standalone",
}
FICTIONAL = {
    "total_assets": 1000,
    "current_assets": 465,
    "current_liabilities": 240,
    "total_liabilities": 450,
    "equity": 550,
    "net_income": -21,
    "inventory": 70,
    "sales": 1370,
    "ebit": 16,
    "retained_earnings": 140,
}


@pytest.fixture
def client(tmp_path, monkeypatch):
    url = os.getenv("SME_TEST_DATABASE_URL", f"sqlite:///{(tmp_path / 'test.sqlite').as_posix()}")
    monkeypatch.setenv("DATABASE_URL", url)
    config = Config("backend/alembic.ini")
    if url.startswith("postgres"):
        # The optional PostgreSQL URL must identify a dedicated test database.
        command.downgrade(config, "base")
    command.upgrade(config, "head")
    settings = Settings(database_url=url, jwt_secret="A" * 40, cookie_secure=False)
    with TestClient(create_app(settings)) as browser:
        yield browser
    if url.startswith("postgres"):
        command.downgrade(config, "base")


def sign_in(browser, email):
    response = browser.post(
        "/api/v1/auth/register",
        json={
            "name": "Fictional test analyst",
            "email": email,
            "password": PASSWORD,
        },
    )
    assert response.status_code == 201, response.text
    session = browser.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert session.status_code == 200, session.text
    return {"Authorization": "Bearer " + session.json()["access_token"]}


def company(browser, headers):
    response = browser.post(
        "/api/v1/companies",
        headers=headers,
        json={
            "name": "Fictional Nile Components",
            "industry": "Manufacturing",
            "country": "EG",
            "currency": "EGP",
            "size": "small",
        },
    )
    assert response.status_code == 201, response.text
    return "/api/v1/companies/" + response.json()["id"]


def test_authentication_rotation_and_isolation(client):
    headers = sign_in(client, "one@example.com")
    root = company(client, headers)
    old = client.cookies.get("sme_session")
    rotated = client.post("/api/v1/auth/refresh")
    assert rotated.status_code == 200
    assert client.cookies.get("sme_session") != old
    fresh = client.cookies.get("sme_session")
    client.cookies.clear()
    assert client.post("/api/v1/auth/refresh", cookies={"sme_session": old}).status_code == 401
    assert client.post("/api/v1/auth/logout", cookies={"sme_session": fresh}).status_code == 204
    assert client.post("/api/v1/auth/refresh", cookies={"sme_session": fresh}).status_code == 401
    stranger = sign_in(client, "two@example.com")
    assert client.get(root, headers=stranger).status_code == 404
    assert client.get("/api/v1/admin/models", headers=stranger).status_code == 403
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    assert (
        client.post(
            "/api/v1/auth/refresh", headers={"Origin": "https://foreign.example"}
        ).status_code
        == 403
    )


def test_live_model_journey(client):
    assert Path("ml/artifacts/active.joblib").is_file(), (
        "Run the real training workflow before acceptance tests."
    )
    assert client.get("/api/v1/health/ready").status_code == 200
    headers = sign_in(client, "analyst@example.com")
    root = company(client, headers)
    assert client.get(root + "/dashboard", headers=headers).json()["latest"] is None

    workbook = client.get("/api/v1/financial-template", headers=headers)
    assert workbook.status_code == 200
    content = load_workbook(io.BytesIO(workbook.content))
    assert content.active["E1"].value == "Fictional example"
    content.close()
    upload = client.post(
        root + "/documents",
        headers=headers,
        files={
            "file": (
                "statement.csv",
                "Account,Value\nTotal assets,1000\nصافي الربح,-21\n",
                "text/csv",
            ),
        },
    )
    assert upload.status_code == 201, upload.text
    extracted = upload.json()
    assert extracted["extraction"]["values"] == {"total_assets": 1000, "net_income": -21}
    assert (
        client.post(
            root + "/documents",
            headers=headers,
            files={"file": ("bad.pdf", b"not a pdf", "application/pdf")},
        ).status_code
        == 422
    )
    document = f"/api/v1/documents/{extracted['id']}"
    new_period = client.post(root + "/financial-periods", headers=headers, json=PERIOD)
    assert new_period.status_code == 201
    period = f"/api/v1/financial-periods/{new_period.json()['id']}/statements"
    payload = {
        "values": FICTIONAL,
        "currency": "EGP",
        "confirmed": True,
        "document_id": extracted["id"],
    }
    assert client.post(period, headers=headers, json=payload).status_code == 422
    assert client.post(document + "/confirm", headers=headers).status_code == 204
    created = client.post(period, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    statement = created.json()["id"]
    validation = client.post(f"/api/v1/statements/{statement}/validate", headers=headers).json()
    assert validation["valid"], validation["errors"]
    assert validation["ratios"]["roa"] == pytest.approx(-0.021)
    result = client.post(
        root + "/assessments",
        headers=headers,
        json={
            "statement_id": statement,
            "model_version": validation["model_version"],
        },
    )
    assert result.status_code == 201, result.text
    assessment = result.json()
    assert 0 <= assessment["score"] <= 1
    assert assessment["explanation"]["contributions"]
    assert assessment["snapshot"]["calibrated_probability"] is None
    details = f"/api/v1/assessments/{assessment['id']}"
    assert client.get(details + "/explanation", headers=headers).json() == assessment["explanation"]
    history = client.get(
        root + "/assessments",
        headers=headers,
        params={
            "category": assessment["category"],
            "from_date": "2025-12-31",
        },
    )
    assert history.json()["total"] == 1
    history_item = history.json()["items"][0]
    assert history_item["snapshot"]["validation"]["valid"] is True
    assert history_item["snapshot"]["model"]["version"] == assessment["model_id"]
    assert history_item["explanation"]["contributions"]
    assert (
        client.get(root + "/financial-trends", headers=headers).json()[0]["values"]["total_assets"]
        == 1e6
    )

    # Updating the input record must preserve the original historical assessment and PDF.
    payload["values"] = FICTIONAL | {"net_income": 63}
    assert (
        client.patch(f"/api/v1/statements/{statement}", headers=headers, json=payload).status_code
        == 200
    )
    assert client.get(details, headers=headers).json()["snapshot"]["values"]["net_income"] == -21
    pdf = client.get(details + "/report", headers=headers)
    assert pdf.status_code == 200
    with pymupdf.open(stream=pdf.content, filetype="pdf") as document_pdf:
        text = "".join(page.get_text() for page in document_pdf)
        assert "Fictional Nile Components" in text
        assert "SHAP contribution" in text
    if output := os.getenv("SME_TEST_REPORT"):
        Path(output).write_bytes(pdf.content)
    stranger = sign_in(client, "outsider@example.com")
    assert client.get(details + "/report", headers=stranger).status_code == 404
    assert client.get(document + "/extraction", headers=stranger).status_code == 404


def test_schema_and_required_inputs(client):
    headers = sign_in(client, "schema@example.com")
    data = client.get("/api/v1/financial-input-schema", headers=headers).json()
    assert required([item["id"] for item in data["features"]]) == {
        item["id"] for item in data["fields"] if item["required"]
    }


def test_unavailable_model_is_explicit(tmp_path):
    config = Settings(
        database_url=f"sqlite:///{(tmp_path / 'empty.sqlite').as_posix()}",
        jwt_secret="C" * 40,
        model_directory=str(tmp_path),
    )
    with TestClient(create_app(config)) as client:
        assert client.get("/api/v1/health/live").status_code == 200
        assert client.get("/api/v1/health/ready").status_code == 503



def test_short_reporting_period_is_rejected_before_record_creation(client):
    headers = sign_in(client, "period-validation@example.com")
    root = company(client, headers)
    invalid = PERIOD | {"period_end": "2025-06-30"}
    response = client.post(root + "/financial-periods", headers=headers, json=invalid)
    assert response.status_code == 422
    assert "complete annual financial reporting period" in response.text
    saved = client.get(root + "/financial-periods", headers=headers)
    assert saved.status_code == 200
    assert saved.json() == []
