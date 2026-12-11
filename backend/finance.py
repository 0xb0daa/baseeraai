"""Authoritative financial statement validation."""

from datetime import date
from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

from shared.features import FIELDS, RATIOS, required


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ReportingPeriod(Input):
    period_start: date
    period_end: date
    reporting_date: date
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    unit_multiplier: Literal[1, 1000, 1000000] = 1
    basis: Literal["standalone", "consolidated"] = "standalone"

    @model_validator(mode="after")
    def validate_dates(self):
        if not self.period_start <= self.period_end <= self.reporting_date:
            raise ValueError(
                "Use a reporting date on or after the period end, with dates in order."
            )
        duration = (self.period_end - self.period_start).days
        if not 350 <= duration <= 380:
            raise ValueError(
                "The active model requires a complete annual financial reporting period "
                "(350–380 days)."
            )
        return self


class StatementInput(Input):
    values: dict[str, FiniteFloat] = Field(max_length=len(FIELDS))
    confirmed: Literal[True]
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    document_id: str | None = Field(default=None, max_length=36)

    @model_validator(mode="after")
    def check_keys(self):
        if unknown := self.values.keys() - FIELDS.keys():
            raise ValueError(f"Unknown financial fields: {', '.join(sorted(unknown))}")
        return self


def validate(values, period, features):
    errors, warnings = [], []
    normalized = {k: v * period.unit_multiplier for k, v in values.items()}
    for name in sorted(required(features) - normalized.keys()):
        errors.append(f"{name}: a value is required.")
    for name, value in normalized.items():
        if not isfinite(value) or abs(value) > 1e18:
            errors.append(f"{name}: amount exceeds the supported numeric range.")
    for name in (
        "total_assets",
        "current_assets",
        "non_current_assets",
        "inventory",
        "cash",
        "total_liabilities",
        "current_liabilities",
        "non_current_liabilities",
    ):
        if normalized.get(name, 0) < 0:
            errors.append(f"{name}: must be nonnegative.")
    assets = normalized.get("total_assets")
    if assets is not None and assets <= 0:
        errors.append("total_assets: must be positive.")
    identities = (
        ("total_assets", "total_liabilities", "equity"),
        ("total_assets", "current_assets", "non_current_assets"),
        ("total_liabilities", "current_liabilities", "non_current_liabilities"),
    )
    for total, left, right in identities:
        if {total, left, right} <= normalized.keys():
            tolerance = max(2 * period.unit_multiplier, 0.005 * abs(normalized[total]))
            if abs(normalized[total] - normalized[left] - normalized[right]) > tolerance:
                errors.append(f"{total} must match {left} plus {right} within reporting tolerance.")
    for component, total in (
        ("current_assets", "total_assets"),
        ("current_liabilities", "total_liabilities"),
        ("inventory", "current_assets"),
    ):
        if {component, total} <= normalized.keys() and normalized[component] > normalized[total]:
            warnings.append(f"{component} exceeds {total}. Verify the account mapping.")
    if normalized.get("equity", 0) < 0:
        warnings.append("Reported book equity is negative.")
    if (
        not 350
        <= (date.fromisoformat(period.period_end) - date.fromisoformat(period.period_start)).days
        <= 380
    ):
        errors.append("The active model requires a complete annual financial reporting period.")
    values = (
        {name: ratio.compute(normalized) for name, ratio in RATIOS.items()} if not errors else {}
    )
    if not errors:
        errors.extend(
            f"{name}: the denominator must be nonzero and the ratio finite."
            for name in features
            if values[name] is None
        )
    return {
        "errors": errors,
        "warnings": warnings,
        "ratios": values,
        "normalized": normalized if not errors else {},
    }
