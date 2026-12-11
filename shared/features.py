"""Versioned financial formulas shared by experiments and serving."""

from collections.abc import Mapping
from dataclasses import asdict, dataclass
from math import isfinite

VERSION = "1.0"
LIMITATIONS = (
    "Historical Polish company data, with no independent validation on Egyptian SMEs. "
    "The score is for decision support and does not estimate absolute bankruptcy probability."
)

GROUPS = {
    "Balance sheet": (
        "total_assets",
        "current_assets",
        "non_current_assets",
        "cash",
        "receivables",
        "inventory",
        "total_liabilities",
        "current_liabilities",
        "non_current_liabilities",
        "short_term_borrowings",
        "long_term_borrowings",
        "interest_bearing_debt",
        "equity",
        "retained_earnings",
        "average_inventory",
    ),
    "Income statement": (
        "sales",
        "cost_of_goods_sold",
        "gross_profit",
        "operating_expenses",
        "operating_income",
        "ebit",
        "ebitda",
        "interest_expense",
        "net_income",
    ),
    "Cash flow": (
        "operating_cash_flow",
        "investing_cash_flow",
        "financing_cash_flow",
        "capital_expenditure",
    ),
}
FIELDS = {name: section for section, names in GROUPS.items() for name in names}
LABELS = {
    "cash": "Cash and cash equivalents",
    "equity": "Total book equity",
    "sales": "Net sales",
    "ebit": "Earnings before interest and taxes",
    "ebitda": "Earnings before interest, taxes, depreciation and amortization",
}


@dataclass(frozen=True)
class Ratio:
    label: str
    numerator: tuple[str, ...]
    denominator: str
    polish: str | None
    taiwan: str | None

    @property
    def fields(self) -> set[str]:
        return {*self.numerator, self.denominator}

    def compute(self, values: Mapping[str, float]) -> float | None:
        if not self.fields <= values.keys() or values[self.denominator] == 0:
            return None
        result = values[self.numerator[0]]
        for name in self.numerator[1:]:
            result -= values[name]
        result /= values[self.denominator]
        return result if isfinite(result) else None


RATIOS = {
    "current_ratio": Ratio(
        "Current ratio",
        ("current_assets",),
        "current_liabilities",
        "current_assets_to_st_liabilities",
        "Current Ratio",
    ),
    "quick_ratio": Ratio(
        "Quick ratio",
        ("current_assets", "inventory"),
        "current_liabilities",
        "ca_minus_inv_to_stl",
        "Quick Ratio",
    ),
    "working_capital_ratio": Ratio(
        "Working capital to assets",
        ("current_assets", "current_liabilities"),
        "total_assets",
        "working_capital_to_total_assets",
        "Working Capital to Total Assets",
    ),
    "cash_ratio": Ratio(
        "Cash ratio", ("cash",), "current_liabilities", None, "Cash/Current Liability"
    ),
    "liabilities_assets": Ratio(
        "Liabilities to assets",
        ("total_liabilities",),
        "total_assets",
        "total_liabilities_to_total_assets",
        "Debt ratio %",
    ),
    "liabilities_equity": Ratio(
        "Liabilities to equity", ("total_liabilities",), "equity", None, "Liability to Equity"
    ),
    "equity_ratio": Ratio(
        "Equity to assets",
        ("equity",),
        "total_assets",
        "equity_to_total_assets",
        "Net worth/Assets",
    ),
    "equity_liabilities": Ratio(
        "Book equity to liabilities",
        ("equity",),
        "total_liabilities",
        "book_equity_to_total_liabilities",
        "Equity to Liability",
    ),
    "roa": Ratio(
        "Return on assets",
        ("net_income",),
        "total_assets",
        "net_profit_to_total_assets",
        "Net Income to Total Assets",
    ),
    "roe": Ratio(
        "Return on equity", ("net_income",), "equity", None, "Net Income to Stockholder's Equity"
    ),
    "net_margin": Ratio(
        "Net profit margin",
        ("net_income",),
        "sales",
        "net_profit_margin",
        "After-tax net Interest Rate",
    ),
    "gross_margin": Ratio(
        "Gross profit margin",
        ("gross_profit",),
        "sales",
        "gross_profit_margin",
        "Gross Profit to Sales",
    ),
    "operating_margin": Ratio(
        "Operating profit margin",
        ("operating_income",),
        "sales",
        "operating_profit_margin",
        "Operating Profit Rate",
    ),
    "ebit_assets": Ratio("EBIT to assets", ("ebit",), "total_assets", "ebit_to_total_assets", None),
    "asset_turnover": Ratio(
        "Asset turnover",
        ("sales",),
        "total_assets",
        "sales_to_total_assets",
        "Total Asset Turnover",
    ),
    "inventory_turnover": Ratio(
        "Inventory turnover",
        ("cost_of_goods_sold",),
        "average_inventory",
        None,
        "Inventory Turnover Rate (times)",
    ),
    "retained_ratio": Ratio(
        "Retained earnings to assets",
        ("retained_earnings",),
        "total_assets",
        "retained_earnings_to_total_assets",
        "Retained Earnings to Total Assets",
    ),
    "interest_coverage": Ratio(
        "Interest coverage",
        ("ebit",),
        "interest_expense",
        None,
        "Interest Coverage Ratio (Interest expense to EBIT)",
    ),
    "operating_cash_ratio": Ratio(
        "Operating cash flow ratio", ("operating_cash_flow",), "current_liabilities", None, None
    ),
    "cashflow_liabilities": Ratio(
        "Operating cash flow to liabilities",
        ("operating_cash_flow",),
        "total_liabilities",
        None,
        "Cash Flow to Liability",
    ),
}

MINIMAL = ("current_ratio", "working_capital_ratio", "liabilities_assets", "roa")
EXTENDED = (*MINIMAL, "quick_ratio", "ebit_assets", "asset_turnover")
ALTMAN = dict(
    zip(
        ("working_capital_ratio", "retained_ratio", "ebit_assets", "equity_liabilities"),
        (6.56, 3.26, 6.72, 1.05),
        strict=True,
    )
)


def required(features: list[str] | tuple[str, ...]) -> set[str]:
    return {"total_assets", "total_liabilities", "equity"}.union(
        *(RATIOS[name].fields for name in features)
    )


def schema(features: list[str] | tuple[str, ...]) -> dict:
    mandatory = required(features)
    return {
        "version": VERSION,
        "features": [{"id": name, **asdict(RATIOS[name])} for name in features],
        "fields": [
            {
                "id": name,
                "label": LABELS.get(name, name.replace("_", " ").capitalize()),
                "section": section,
                "required": name in mandatory,
                "description": f"Report the {LABELS.get(name, name.replace('_', ' ')).lower()} amount "
                "in the period currency and unit.",
            }
            for name, section in FIELDS.items()
        ],
    }


def altman(ratios: Mapping[str, float | None]) -> dict:
    z = 0.0
    for name, coefficient in ALTMAN.items():
        value = ratios.get(name)
        if value is None:
            return {
                "name": "Altman Z-double-prime",
                "status": "unavailable",
                "reason": "Requires working capital, retained earnings, EBIT, assets, "
                "book equity and nonzero liabilities.",
            }
        z += coefficient * value
    if not isfinite(z):
        return {"name": "Altman Z-double-prime", "status": "unavailable", "reason": "Out of range."}
    return {
        "name": "Altman Z-double-prime",
        "status": "available",
        "score": z,
        "zone": "Distress" if z < 1.1 else "Grey" if z <= 2.6 else "Above grey zone",
        "interpretation": "Historical reference for nonfinancial firms. "
        "Lower values indicate greater distress under this formula.",
    }
