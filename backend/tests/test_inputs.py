"""Statement input formats and financially meaningful validation cases."""

import io
from types import SimpleNamespace

import pymupdf
import pytest
from openpyxl import load_workbook

from backend.documents import extract, template
from backend.finance import ReportingPeriod, validate
from shared.features import MINIMAL


def test_xlsx_template_uses_entered_amounts_only():
    raw = template(MINIMAL)
    book = load_workbook(io.BytesIO(raw))
    sheet = book.active
    for row in sheet.iter_rows():
        if row[0].value == "total_assets":
            row[1].value = 3200
        if row[0].value == "currency":
            row[1].value = "EGP"
        if row[0].value == "net_income":
            row[1].value = "=1+2"
    buffer = io.BytesIO()
    book.save(buffer)
    extraction = extract("review.xlsx", buffer.getvalue())
    assert extraction["values"] == {"total_assets": 3200}
    assert extraction["metadata"] == {"currency": "EGP"}
    assert extraction["candidates"]["total_assets"][0]["reference"].startswith("Financial input!B")


def test_pdf_marks_multi_period_values_ambiguous():
    with pymupdf.open() as source:
        page = source.new_page()
        page.insert_text((36, 36), "Total assets 1,250 1,100")
        page.insert_text((36, 52), "Total liabilities 400")
        content = source.tobytes()
    extraction = extract("review.pdf", content)
    assert extraction["values"] == {"total_liabilities": 400}
    assert len(extraction["candidates"]["total_assets"]) == 2
    assert extraction["candidates"]["total_liabilities"][0]["reference"] == "Page 1"
    assert extraction["warnings"]


def test_negative_equity_and_loss_with_valid_accounting():
    period = SimpleNamespace(
        unit_multiplier=1000, period_start="2025-01-01", period_end="2025-12-31"
    )
    values = {
        "total_assets": 100,
        "total_liabilities": 120,
        "equity": -20,
        "current_assets": 42,
        "current_liabilities": 30,
        "net_income": -5,
    }
    result = validate(values, period, MINIMAL)
    assert result["errors"] == []
    assert result["warnings"] == ["Reported book equity is negative."]
    assert result["normalized"]["equity"] == -20000
    bad = validate(values | {"total_liabilities": 60}, period, MINIMAL)
    assert bad["errors"]
    zero = validate(values | {"current_liabilities": 0}, period, MINIMAL)
    assert zero["errors"] == [
        "current_ratio: the denominator must be nonzero and the ratio finite."
    ]



def test_reporting_period_requires_annual_length_before_persistence():
    base = {
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "reporting_date": "2026-01-12",
        "currency": "EGP",
    }
    assert ReportingPeriod.model_validate(base).period_end.isoformat() == "2025-12-31"
    with pytest.raises(ValueError, match="complete annual financial reporting period"):
        ReportingPeriod.model_validate(base | {"period_end": "2025-06-30"})
    with pytest.raises(ValueError, match="complete annual financial reporting period"):
        ReportingPeriod.model_validate(base | {"period_start": "2025-02-01"})
