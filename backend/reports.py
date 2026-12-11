"""PDF rendering from immutable assessment snapshots."""

from html import escape
from io import BytesIO

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from shared.features import LABELS, RATIOS

NAVY = colors.HexColor("#10273C")
TEAL = colors.HexColor("#13796F")
RUST = colors.HexColor("#AB482E")
SLATE = colors.HexColor("#536779")


def chart(contributions, output_space):
    drawing = Drawing(460, len(contributions) * 22 + 39)
    axis = 314
    maximum = max((abs(row["contribution"]) for row in contributions), default=0) or 1
    drawing.add(Line(axis, 21, axis, drawing.height - 12, strokeColor=SLATE))
    for i, row in enumerate(contributions):
        y = drawing.height - 24 - i * 22
        value = row["contribution"]
        change = value / maximum * 100
        drawing.add(String(0, y + 3, row["label"], fontSize=9, fillColor=NAVY))
        drawing.add(
            Rect(
                axis + min(0, change),
                y,
                abs(change),
                11,
                fillColor=RUST if value > 0 else TEAL,
                strokeColor=None,
            )
        )
        drawing.add(String(455, y + 2, f"{value:+.3f}", textAnchor="end", fontSize=8))
    drawing.add(String(0, 5, f"SHAP contribution in {output_space}", fontSize=8, fillColor=SLATE))
    return drawing


def make_pdf(assessment):
    snapshot = assessment.snapshot
    company, period = snapshot["company"], snapshot["period"]
    explanation = assessment.explanation
    stream = BytesIO()
    pdf = SimpleDocTemplate(
        stream,
        title="SME financial distress assessment",
        author="SME Financial Distress Platform",
        leftMargin=48,
        rightMargin=48,
    )
    styles = getSampleStyleSheet()
    styles["Title"].textColor = NAVY
    styles["Heading2"].textColor = TEAL

    def paragraph(value, style="BodyText"):
        return Paragraph(escape(str(value)), styles[style])

    def table(rows):
        obj = Table(
            [[paragraph(v) for v in row] for row in rows],
            colWidths=[315, 153],
            repeatRows=1,
            hAlign="LEFT",
        )
        obj.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCEEEB")),
                    (
                        "ROWBACKGROUNDS",
                        (0, 1),
                        (-1, -1),
                        [colors.white, colors.HexColor("#F3F6F8")],
                    ),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return obj

    benchmark = snapshot["benchmark"]
    traditional = (
        f"{benchmark['score']:.3f} ({benchmark['zone']}). {benchmark['interpretation']}"
        if benchmark["status"] == "available"
        else benchmark["reason"]
    )
    data = [
        paragraph("Financial distress assessment", "Title"),
        paragraph(f"{company['name']} | {company['industry']} | {company['country']}", "Heading2"),
        paragraph(
            f"Reporting period {period['period_start']} to {period['period_end']} "
            f"({period['currency']}, {period['basis']}). Issued {assessment.created_at:%Y-%m-%d}."
        ),
        paragraph("Executive summary", "Heading2"),
        paragraph(
            f"{assessment.category.capitalize()} predicted risk. Model risk score "
            f"{assessment.score:.4f} with a decision threshold of {snapshot['threshold']:.4f}. "
            f"Outcome: {snapshot['target']}. Model: {assessment.model_id}."
        ),
        paragraph(snapshot["limitations"]),
        paragraph("Risk factors", "Heading2"),
        paragraph(
            f"Reference output {explanation['baseline']:.4f}. {explanation['interpretation']}"
        ),
        chart(explanation["contributions"], explanation["output_space"]),
        paragraph("Traditional benchmark", "Heading2"),
        paragraph(f"{benchmark['name']}: {traditional}"),
        paragraph("Historical comparison", "Heading2"),
    ]
    previous = snapshot.get("previous")
    data.append(
        paragraph(
            f"Previous period {previous['period_end']}. Score {previous['score']:.4f} under "
            f"{previous['model_id']}. Compare only like-for-like model versions and reporting bases."
            if previous
            else "No earlier assessment was available when this report was created."
        )
    )
    data.extend(
        [
            paragraph("Financial inputs", "Heading2"),
            table(
                [["Account", f"{period['currency']} × {period['unit_multiplier']}"]]
                + [
                    [LABELS.get(k, k.replace("_", " ").capitalize()), f"{v:,.2f}"]
                    for k, v in snapshot["values"].items()
                ]
            ),
            paragraph("Calculated ratios", "Heading2"),
            table(
                [["Ratio", "Value"]]
                + [
                    [RATIOS[k].label, f"{v:.4f}"]
                    for k, v in snapshot["ratios"].items()
                    if v is not None
                ]
            ),
            paragraph("Validation notes", "Heading2"),
        ]
    )
    data.extend(
        paragraph(item) for item in snapshot["warnings"] or ["No additional validation warnings."]
    )
    data.extend(
        [
            Spacer(1, 10),
            paragraph(
                "Decision support only. Obtain independent financial advice before making material decisions."
            ),
        ]
    )

    def footer(canvas, doc):
        canvas.setStrokeColor(colors.HexColor("#D8E1E7"))
        canvas.line(48, 46, doc.pagesize[0] - 48, 46)
        canvas.setFillColor(SLATE)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(48, 32, f"SME Financial Distress Platform  |  {assessment.id}")
        canvas.drawRightString(doc.pagesize[0] - 48, 32, str(doc.page))

    pdf.build(data, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()
