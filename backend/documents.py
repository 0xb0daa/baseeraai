"""Local, bounded parsing and reviewable account extraction."""

import csv
import io
import re
import unicodedata
import zipfile
from pathlib import PurePath

import pymupdf
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from shared.features import FIELDS, LABELS, schema

LIMIT = 8 * 1024 * 1024
EXTENSIONS = {".xlsx", ".csv", ".pdf"}
METADATA = {
    "period_start": "Reporting period start (YYYY-MM-DD)",
    "period_end": "Reporting period end (YYYY-MM-DD)",
    "reporting_date": "Statement reporting date (YYYY-MM-DD)",
    "currency": "ISO currency code (e.g. EGP)",
    "unit_multiplier": "1, 1000 or 1000000",
    "basis": "standalone or consolidated",
}
ALIASES = {
    "total_assets": ["إجمالي الأصول", "اجمالي الاصول", "total assets"],
    "current_assets": ["الأصول المتداولة", "current assets", "total current assets"],
    "total_liabilities": ["إجمالي الالتزامات", "total liabilities"],
    "current_liabilities": [
        "الالتزامات المتداولة",
        "total current liabilities",
        "short term liabilities",
    ],
    "equity": ["حقوق الملكية", "total equity", "shareholders equity", "total shareholders equity"],
    "net_income": ["صافي الربح", "net profit", "net profit after tax", "profit for the year"],
    "sales": ["صافي المبيعات", "الإيرادات", "net revenue", "revenue", "sales"],
    "retained_earnings": ["الأرباح المحتجزة", "retained profits"],
    "cash": ["النقدية وما في حكمها", "cash equivalents"],
    "inventory": ["المخزون", "inventories"],
    "ebit": ["الربح قبل الفوائد والضرائب", "EBIT"],
}


def simplify(label):
    return " ".join(
        re.sub(
            r"[^\w\s]", " ", unicodedata.normalize("NFKC", str(label).lower()).replace("_", " ")
        ).split()
    )


LOOKUP = {
    simplify(label): name
    for name in (*FIELDS, *METADATA)
    for label in (name, LABELS.get(name, name), *ALIASES.get(name, []))
}
NUMBER = re.compile(r"(?<!\S)\(?[+\-−]?\d[\d,.٬٫]*\)?(?!\S)")


def numeric(cell):
    if isinstance(cell, bool):
        raise ValueError
    value = str(cell).strip().translate(str.maketrans({"−": "-", "٬": ",", "٫": "."}))
    if value.startswith("(") and value.endswith(")"):
        value = "-" + value[1:-1]
    if "," in value and not re.fullmatch(r"[+-]?\d{1,3}(,\d{3})+(\.\d+)?", value):
        raise ValueError
    result = float(value.replace(",", ""))
    if not -1e18 <= result <= 1e18:
        raise ValueError
    return result


def xlsx_rows(content):
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        entries = archive.infolist()
        if (
            not entries
            or len(entries) > 250
            or sum(e.file_size for e in entries) > 32 * 1024 * 1024
        ):
            raise ValueError("Spreadsheet exceeds the safe archive limits.")
        for entry in entries:
            name = entry.filename.lower()
            if (
                ".." in name.split("/")
                or "\\" in name
                or name.startswith("/")
                or any(marker in name for marker in ("vbaproject", "externallinks", "/embeddings/"))
            ):
                raise ValueError("Spreadsheet contains unsupported embedded or external content.")
    book = load_workbook(io.BytesIO(content), read_only=True, data_only=False, keep_links=False)
    try:
        sheets = [book["Financial input"]] if "Financial input" in book else book.worksheets[:10]
        for sheet in sheets:
            if (sheet.max_row or 0) > 5000 or (sheet.max_column or 0) > 80:
                raise ValueError("Spreadsheet exceeds supported row or column limits.")
            for _i, row in enumerate(
                sheet.iter_rows(
                    max_row=min(sheet.max_row or 5000, 5000),
                    max_col=min(sheet.max_column or 25, 25),
                ),
                1,
            ):
                indexed = [
                    (cell.value, f"{sheet.title}!{cell.coordinate}")
                    for cell in row
                    if cell.value is not None and cell.data_type != "f"
                ]
                if len(indexed) < 2:
                    continue
                label = indexed[0][0]
                if sheet.title == "Financial input":
                    # Column B is the entry cell. Column E contains fictional examples.
                    label_cell, amount_cell = row[:2]
                    if amount_cell.value is not None and amount_cell.data_type != "f":
                        yield (
                            label_cell.value,
                            [(amount_cell.value, f"{sheet.title}!{amount_cell.coordinate}")],
                        )
                else:
                    yield label, indexed[1:]
    finally:
        book.close()


def csv_rows(content):
    text = content.decode("utf-8-sig")
    for index, row in enumerate(csv.reader(io.StringIO(text)), 1):
        if index > 10000 or len(row) > 80:
            raise ValueError("CSV exceeds supported row or column limits.")
        if len(row) > 1:
            yield (
                row[0],
                [(cell, f"Row {index}, column {col}") for col, cell in enumerate(row[1:], 2)],
            )


def pdf_rows(content, ocr):
    with pymupdf.open(stream=content, filetype="pdf") as document:
        if document.needs_pass or document.page_count > 40:
            raise ValueError("Use an unlocked PDF with at most 40 pages.")
        for page in document:
            text = page.get_text(sort=True)
            if ocr and len(text.strip()) < 20 and page.rect.width * page.rect.height < 2_000_000:
                text = page.get_text(
                    textpage=page.get_textpage_ocr(language="eng+ara", dpi=130, full=True)
                )
            for line in text.splitlines():
                line = " ".join(line.split())
                found = list(NUMBER.finditer(line))
                if found:
                    yield (
                        line[: found[0].start()],
                        [(m.group(), f"Page {page.number + 1}") for m in found],
                    )


def extract(filename, content, ocr=False):
    suffix = PurePath(filename).suffix.lower()
    if suffix not in EXTENSIONS or not content or len(content) > LIMIT:
        raise ValueError("Upload a nonempty PDF, XLSX or UTF-8 CSV of at most 8 MiB.")
    if suffix == ".pdf" and not content.startswith(b"%PDF-"):
        raise ValueError("The contents do not match the PDF format.")
    rows = {
        ".xlsx": lambda: xlsx_rows(content),
        ".csv": lambda: csv_rows(content),
        ".pdf": lambda: pdf_rows(content, ocr),
    }
    candidates = {}
    for label, amounts in rows[suffix]():
        key = LOOKUP.get(simplify(label))
        if not key:
            continue
        for cell, reference in amounts:
            try:
                if key in FIELDS:
                    value = numeric(cell)
                elif cell is None or not str(cell).strip():
                    continue
                else:
                    value = str(cell).strip()[:100]
            except ValueError:
                continue
            choices = candidates.setdefault(key, [])
            choice = {"value": value, "reference": reference}
            if len(choices) < 20 and choice not in choices:
                choices.append(choice)
    verified_candidates = {
        name: rows[0]["value"]
        for name, rows in candidates.items()
        if len({r["value"] for r in rows}) == 1
    }
    warnings = [
        f"{name}: several candidate values. Select the correct period manually."
        for name in candidates
        if name not in verified_candidates
    ]
    if not any(name in FIELDS for name in verified_candidates):
        warnings.append("No unambiguous financial accounts extracted. Enter values manually.")
    return {
        "values": {k: v for k, v in verified_candidates.items() if k in FIELDS},
        "metadata": {k: v for k, v in verified_candidates.items() if k in METADATA},
        "candidates": candidates,
        "warnings": warnings,
        "status": "review_required",
    }


def template(features):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Financial input"
    sheet.append(["Field", "Your value", "Required", "Description", "Fictional example"])
    example = {
        "total_assets": 1000,
        "total_liabilities": 450,
        "equity": 550,
        "current_assets": 480,
        "current_liabilities": 250,
        "net_income": 70,
        "inventory": 90,
        "ebit": 105,
        "sales": 1100,
        "retained_earnings": 220,
        "period_start": "2025-01-01",
        "period_end": "2025-12-31",
        "reporting_date": "2026-01-10",
        "currency": "EGP",
        "unit_multiplier": 1,
        "basis": "standalone",
    }
    for name, description in METADATA.items():
        sheet.append([name, None, "Yes", description, example.get(name)])
        if name in ("basis", "unit_multiplier"):
            choices = "standalone,consolidated" if name == "basis" else "1,1000,1000000"
            validation = DataValidation(type="list", formula1=f'"{choices}"', showErrorMessage=True)
            sheet.add_data_validation(validation)
            validation.add(f"B{sheet.max_row}")
    for field in schema(features)["fields"]:
        name = field["id"]
        sheet.append(
            [
                name,
                None,
                "Yes" if field["required"] else "Optional",
                field["description"],
                example.get(name),
            ]
        )
    for cell in sheet[1]:
        cell.fill = PatternFill("solid", fgColor="10273C")
        cell.font = Font(color="FFFFFF", bold=True)
    for col, width in zip("ABCDE", (30, 22, 16, 72, 22), strict=True):
        sheet.column_dimensions[col].width = width
    sheet.freeze_panes = "B2"
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
