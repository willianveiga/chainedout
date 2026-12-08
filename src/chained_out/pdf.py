"""Render a JSON Resume document as a PDF."""

from io import BytesIO
from typing import Any

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from reportlab.platypus.flowables import Flowable

Resume = dict[str, Any]


def _text(value: Any) -> str:
    """Escape a value for use in a ReportLab paragraph."""
    from xml.sax.saxutils import escape

    return escape(str(value)) if value not in (None, "") else ""


def _joined(*values: Any, separator: str = " · ") -> str:
    return separator.join(text for value in values if (text := _text(value)))


def _add_section(
    story: list[Flowable], title: str, entries: list[Resume], styles: dict[str, ParagraphStyle]
) -> None:
    if not entries:
        return
    story.append(Paragraph(title, styles["section"]))
    for entry in entries:
        heading = _joined(
            entry.get("position")
            or entry.get("studyType")
            or entry.get("title")
            or entry.get("name"),
            entry.get("name")
            if entry.get("position")
            else entry.get("institution") or entry.get("area"),
        )
        dates = _joined(
            entry.get("startDate") or entry.get("date"), entry.get("endDate"), separator=" – "
        )
        details = _joined(dates, entry.get("location"), entry.get("issuer") or entry.get("awarder"))
        if heading:
            story.append(Paragraph(heading, styles["entry_heading"]))
        if details:
            story.append(Paragraph(details, styles["details"]))
        description = entry.get("summary") or entry.get("description")
        if description:
            story.append(Paragraph(_text(description), styles["body"]))
        courses = entry.get("courses", [])
        if courses:
            story.append(Paragraph(f"Courses: {_joined(*courses, separator=', ')}", styles["body"]))
        story.append(Spacer(1, 2 * mm))


def render_pdf(resume: Resume) -> bytes:
    """Return a readable PDF representation of a JSON Resume document."""
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=str(resume.get("basics", {}).get("name", "Resume")),
    )
    sample_styles = getSampleStyleSheet()
    styles = {
        "name": ParagraphStyle(
            "ResumeName", parent=sample_styles["Title"], alignment=TA_CENTER, spaceAfter=4
        ),
        "contact": ParagraphStyle(
            "ResumeContact", parent=sample_styles["Normal"], alignment=TA_CENTER, spaceAfter=8
        ),
        "section": ParagraphStyle(
            "ResumeSection", parent=sample_styles["Heading2"], spaceBefore=7, spaceAfter=4
        ),
        "entry_heading": ParagraphStyle(
            "ResumeEntryHeading", parent=sample_styles["Heading3"], spaceAfter=2
        ),
        "details": ParagraphStyle(
            "ResumeDetails", parent=sample_styles["Italic"], textColor="#555555", spaceAfter=3
        ),
        "body": sample_styles["BodyText"],
    }
    story: list[Flowable] = []
    basics = resume.get("basics", {})
    story.append(Paragraph(_text(basics.get("name", "Resume")), styles["name"]))
    contact = _joined(
        basics.get("label"), basics.get("email"), basics.get("phone"), basics.get("url")
    )
    if contact:
        story.append(Paragraph(contact, styles["contact"]))
    if summary := basics.get("summary"):
        story.append(Paragraph(_text(summary), styles["body"]))

    _add_section(story, "Experience", resume.get("work", []), styles)
    _add_section(story, "Education", resume.get("education", []), styles)
    _add_section(story, "Projects", resume.get("projects", []), styles)
    _add_section(story, "Certificates", resume.get("certificates", []), styles)
    _add_section(story, "Awards", resume.get("awards", []), styles)

    skills = [entry.get("name") for entry in resume.get("skills", []) if entry.get("name")]
    if skills:
        story.append(Paragraph("Skills", styles["section"]))
        story.append(Paragraph(_joined(*skills, separator=", "), styles["body"]))
    languages = [
        _joined(entry.get("language"), entry.get("fluency"), separator=" — ")
        for entry in resume.get("languages", [])
    ]
    if languages:
        story.append(Paragraph("Languages", styles["section"]))
        story.append(Paragraph(_joined(*languages, separator=", "), styles["body"]))

    document.build(story)
    return buffer.getvalue()
