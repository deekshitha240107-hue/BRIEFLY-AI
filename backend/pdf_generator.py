from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    ListFlowable,
    ListItem,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

if __package__:
    from .schemas import RefinedBriefResponse
else:
    from schemas import RefinedBriefResponse


NAVY = colors.HexColor("#0b163d")
BLUE = colors.HexColor("#1d4ed8")
SLATE = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#f4f6fb")
BORDER = colors.HexColor("#cbd5e1")
AMBER_BG = colors.HexColor("#fef3c7")
AMBER_TEXT = colors.HexColor("#92400e")


def _safe(text: str) -> str:
    return escape(text or "").replace("\n", "<br/>")


def build_brief_pdf(brief: RefinedBriefResponse) -> BytesIO:
    """Generate a clean, paginated A4 project brief PDF using ReportLab."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title=f"{brief.project_title} - Briefly AI Project Brief",
        author="Briefly AI by Team ClarityX",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "BriefTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=NAVY,
        spaceAfter=4,
    )
    eyebrow_style = ParagraphStyle(
        "Eyebrow",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=BLUE,
        spaceAfter=6,
    )
    section_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=16,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=4,
        keepWithNext=True,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=colors.HexColor("#1e293b"),
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "MetaText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=SLATE,
    )

    story = []
    story.append(Paragraph("BRIEFLY AI  |  TEAM CLARITYX  |  PROJECT BRIEF", eyebrow_style))
    story.append(Paragraph(_safe(brief.project_title), title_style))

    # Draft status banner
    banner = Table(
        [[Paragraph(f"<b>{_safe(brief.status_label)}</b>  •  Clarity Score: {brief.clarity_score_before}/100 → {brief.clarity_score_after}/100", ParagraphStyle("Banner", parent=meta_style, textColor=AMBER_TEXT, fontSize=8.5))]],
        colWidths=[doc.width],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#fcd34d")),
            ]
        )
    )
    story.append(Spacer(1, 4))
    story.append(banner)
    story.append(Spacer(1, 6))
    story.append(Paragraph(f"Generated: {_safe(brief.generated_at)}", meta_style))
    story.append(Spacer(1, 4))
    story.append(HRFlowable(width="100%", thickness=0.8, color=BORDER))

    def add_section(heading: str, items: list[str], empty_text: str = "None specified yet."):
        story.append(Paragraph(heading, section_style))
        if not items:
            story.append(Paragraph(f"<i>{_safe(empty_text)}</i>", meta_style))
            return
        bullets = [
            ListItem(Paragraph(_safe(entry), body_style), leftIndent=12)
            for entry in items
        ]
        story.append(
            ListFlowable(
                bullets,
                bulletType="bullet",
                start="•",
                bulletFontSize=9,
                bulletColor=BLUE,
                leftIndent=10,
            )
        )

    story.append(Paragraph("1. Executive Overview", section_style))
    story.append(Paragraph(_safe(brief.executive_overview), body_style))

    add_section("2. Objectives", brief.objectives)
    add_section("3. Target Users & Roles", brief.target_users)
    add_section("4. In-Scope Deliverables", brief.in_scope)
    add_section("5. Out of Scope / Deferred", brief.out_of_scope, "No exclusions recorded yet.")
    add_section("6. Confirmed Functional Requirements", brief.confirmed_functional_requirements)
    add_section("7. Non-Functional Considerations", brief.non_functional_considerations)
    add_section("8. Constraints", brief.constraints)
    add_section(
        "9. Assumptions Requiring Client Approval",
        brief.assumptions_requiring_approval,
        "No pending unapproved assumptions.",
    )
    add_section(
        "10. Unresolved Questions & Open Items",
        brief.unresolved_questions,
        "All clarification questions addressed.",
    )
    add_section(
        "11. Suggested Technology Direction (AI Suggestion — Not Confirmed)",
        brief.suggested_tech_direction,
    )
    add_section("12. Expected Outcomes & Success Criteria", brief.expected_outcomes)

    if brief.decision_history:
        story.append(Paragraph("13. Review & Decision History", section_style))
        rows = [["Action", "Item", "Note"]]
        for entry in brief.decision_history[:25]:
            rows.append([
                Paragraph(_safe(entry.action), meta_style),
                Paragraph(_safe(entry.item), meta_style),
                Paragraph(_safe(entry.note), meta_style),
            ])
        table = Table(rows, colWidths=[doc.width * 0.18, doc.width * 0.44, doc.width * 0.38], repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), LIGHT_BG),
                    ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(table)

    def _footer(canvas, doc_obj):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(SLATE)
        canvas.drawString(
            18 * mm,
            10 * mm,
            "Briefly AI (Team ClarityX) — Draft pending human review",
        )
        canvas.drawRightString(
            A4[0] - 18 * mm,
            10 * mm,
            f"Page {doc_obj.page}",
        )
        canvas.restoreState()

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buffer.seek(0)
    return buffer
