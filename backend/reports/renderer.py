from __future__ import annotations

from datetime import datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from backend.models import ReportResponse


def render_report_pdf(report_response: ReportResponse, output_path: str | Path) -> Path:
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output),
        pagesize=A4,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.7 * inch,
        bottomMargin=0.7 * inch,
        title=f"BioLens Report - {report_response.query}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BioLensTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=10,
    )
    subtitle_style = ParagraphStyle(
        "BioLensSubtitle",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        textColor=colors.HexColor("#475569"),
        spaceAfter=10,
    )
    heading_style = ParagraphStyle(
        "BioLensHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=12,
        spaceAfter=7,
    )
    body_style = ParagraphStyle(
        "BioLensBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=6,
    )
    takeaway_style = ParagraphStyle(
        "BioLensTakeaway",
        parent=body_style,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#0B3B60"),
        spaceAfter=7,
    )
    bullet_style = ParagraphStyle(
        "BioLensBullet",
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=4,
    )
    label_style = ParagraphStyle(
        "BioLensLabel",
        parent=body_style,
        spaceAfter=5,
    )
    meta_style = ParagraphStyle(
        "BioLensMeta",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=4,
    )
    small_heading_style = ParagraphStyle(
        "BioLensSmallHeading",
        parent=styles["Heading4"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        textColor=colors.HexColor("#334155"),
        spaceAfter=4,
    )

    story = [
        Paragraph("BioLens Competitive Landscape Report", title_style),
        Paragraph(f"Research target: {escape(report_response.query)}", subtitle_style),
        Paragraph(
            f"<b>Generated:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')} | "
            f"<b>Status:</b> {report_response.status}",
            meta_style,
        ),
        Paragraph(
            "For research support only. This report summarizes public information and AI synthesis; "
            "it is not a substitute for expert scientific, legal, or regulatory review.",
            meta_style,
        ),
        Spacer(1, 6),
    ]

    story.extend(_build_snapshot(report_response, small_heading_style, body_style))

    if report_response.report is None:
        story.extend(_warning_block("No synthesized report content was available.", body_style))
    else:
        report = report_response.report
        sections = [
            ("Market Overview", report.market_overview),
            ("Prior Art", report.prior_art),
            ("Clinical Trials", report.clinical_trials),
            ("Patent Landscape", report.patent_landscape),
            ("Competitive Intelligence", report.competitive_intel),
            ("Recommendations", report.recommendations),
        ]
        for title, content in sections:
            story.append(Paragraph(title, heading_style))
            story.extend(render_section_content(content, takeaway_style, bullet_style, label_style, body_style))

        story.append(Paragraph("Opportunity Score", heading_style))
        story.append(Paragraph(_format_opportunity_text(report.opportunity_score), takeaway_style))

        if report.data_gaps:
            story.append(Paragraph("Data Gaps", heading_style))
            story.extend(render_list_items(report.data_gaps, bullet_style))

        if report.source_warnings:
            story.append(Paragraph("Source Warnings", heading_style))
            story.extend(render_list_items(report.source_warnings, bullet_style))

    raw_warnings = collect_raw_warnings(report_response)
    if raw_warnings:
        story.append(Paragraph("Fetcher Warnings", heading_style))
        story.extend(render_list_items(raw_warnings, bullet_style))

    doc.build(story)
    return output


def collect_raw_warnings(report_response: ReportResponse) -> list[str]:
    bundle = report_response.raw_data
    warnings: list[str] = []
    for item in [bundle.pubmed, bundle.clinical_trials, bundle.openfda, bundle.europe_pmc]:
        if item and item.status == "error" and item.message:
            warnings.append(item.message)
    warnings.extend(bundle.patents.warnings)
    return warnings


def render_section_content(
    content: str,
    takeaway_style: ParagraphStyle,
    bullet_style: ParagraphStyle,
    label_style: ParagraphStyle,
    body_style: ParagraphStyle,
) -> list[Paragraph]:
    lines = [line.strip() for line in content.splitlines() if line.strip()]
    if not lines:
        return [Paragraph("No content available.", body_style)]

    flowables: list[Paragraph] = [Paragraph(to_inline_markup(lines[0]), takeaway_style)]
    for line in lines[1:]:
        flowables.append(_line_to_paragraph(line, bullet_style, label_style, body_style))
    return flowables


def render_list_items(items: list[str], bullet_style: ParagraphStyle) -> list[Paragraph]:
    return [Paragraph(f"• {escape(item)}", bullet_style) for item in items]


def _line_to_paragraph(
    line: str,
    bullet_style: ParagraphStyle,
    label_style: ParagraphStyle,
    body_style: ParagraphStyle,
) -> Paragraph:
    cleaned = line.strip()
    if cleaned.startswith(("- ", "* ", "• ")):
        return Paragraph(f"• {to_inline_markup(cleaned[2:].strip())}", bullet_style)

    if ":" in cleaned:
        label, rest = cleaned.split(":", 1)
        if 0 < len(label) <= 36 and rest.strip():
            return Paragraph(f"<b>{escape(label.strip())}:</b> {to_inline_markup(rest.strip())}", label_style)

    return Paragraph(to_inline_markup(cleaned), body_style)


def _build_snapshot(
    report_response: ReportResponse,
    heading_style: ParagraphStyle,
    body_style: ParagraphStyle,
) -> list:
    source_rows = [["Source", "Status", "Notes"]]
    for label, status, note in _source_status_rows(report_response):
        source_rows.append([label, status, note])

    summary_table = Table(
        [
            [
                Paragraph("<b>Executive Snapshot</b>", heading_style),
                Paragraph(
                    f"<b>Opportunity Score</b><br/>{report_response.report.opportunity_score if report_response.report else 'N/A'}",
                    body_style,
                ),
            ]
        ],
        colWidths=[4.8 * inch, 1.3 * inch],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E0F2FE")),
                ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#7DD3FC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    sources_table = Table(source_rows, colWidths=[1.45 * inch, 0.95 * inch, 4.1 * inch])
    sources_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    return [
        summary_table,
        Spacer(1, 8),
        Paragraph("Source Coverage", heading_style),
        sources_table,
        Spacer(1, 8),
    ]


def _source_status_rows(report_response: ReportResponse) -> list[tuple[str, str, str]]:
    bundle = report_response.raw_data
    rows = [
        ("PubMed", bundle.pubmed.status.upper(), bundle.pubmed.message or f"{len(bundle.pubmed.data)} records"),
        (
            "ClinicalTrials",
            bundle.clinical_trials.status.upper(),
            bundle.clinical_trials.message or f"{len(bundle.clinical_trials.data)} records",
        ),
        (
            "OpenFDA",
            (bundle.openfda.status if bundle.openfda else "ok").upper(),
            (bundle.openfda.message if bundle.openfda else None) or f"{len(bundle.openfda.data) if bundle.openfda else 0} records",
        ),
        (
            "Europe PMC",
            (bundle.europe_pmc.status if bundle.europe_pmc else "ok").upper(),
            (bundle.europe_pmc.message if bundle.europe_pmc else None) or f"{len(bundle.europe_pmc.data) if bundle.europe_pmc else 0} records",
        ),
        (
            "US Patents",
            bundle.patents.patentsview.status.upper(),
            bundle.patents.patentsview.message or "Available",
        ),
        (
            "Global/PCT",
            bundle.patents.epo_ops.status.upper(),
            bundle.patents.epo_ops.message or "Available",
        ),
    ]
    return [(name, status.replace("ERROR", "Warning"), escape(note)) for name, status, note in rows]


def _format_opportunity_text(score: int) -> str:
    if score >= 8:
        band = "High whitespace opportunity"
    elif score >= 5:
        band = "Moderate opportunity"
    else:
        band = "Crowded or high-risk space"
    return f"{score}/10 - {band}"


def to_inline_markup(text: str) -> str:
    return escape(text)


def escape(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _warning_block(message: str, style: ParagraphStyle) -> list[Paragraph]:
    return [Paragraph(escape(message), style)]
