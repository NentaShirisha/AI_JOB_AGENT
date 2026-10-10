"""Validate an edited CV and export it as an ATS-friendly DOCX or PDF (single column, plain text)."""

import html
import re
from io import BytesIO
from typing import Any

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

CONTACT_KEYS = ("email", "phone", "location", "linkedin", "github", "portfolio")


def _s(value: Any, limit: int = 600) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()[:limit]


def _list(value: Any, limit: int = 40, item_limit: int = 300) -> list[str]:
    if not isinstance(value, list):
        return []
    return [_s(item, item_limit) for item in value[:limit] if _s(item, item_limit)]


def normalize_cv(data: Any) -> dict[str, Any]:
    """Coerce an edited CV into the expected shape; raises ValueError if unusable."""
    if not isinstance(data, dict):
        raise ValueError("CV must be an object.")
    contact = data.get("contact") if isinstance(data.get("contact"), dict) else {}
    cv = {
        "name": _s(data.get("name"), 255),
        "headline": _s(data.get("headline"), 120),
        "contact": {key: _s(contact.get(key), 255) for key in CONTACT_KEYS if _s(contact.get(key), 255)},
        "summary": _s(data.get("summary"), 1500),
        "skills": _list(data.get("skills"), 40, 80),
        "experience": [
            {
                "designation": _s(item.get("designation"), 255),
                "company": _s(item.get("company"), 255),
                "start_date": _s(item.get("start_date"), 32),
                "end_date": _s(item.get("end_date"), 32),
                "bullets": _list(item.get("bullets"), 8, 400),
            }
            for item in (data.get("experience") or [])[:12]
            if isinstance(item, dict) and (_s(item.get("company")) or _s(item.get("designation")))
        ],
        "projects": [
            {
                "name": _s(item.get("name"), 255),
                "description": _s(item.get("description"), 700),
                "technologies": _list(item.get("technologies"), 15, 60),
            }
            for item in (data.get("projects") or [])[:8]
            if isinstance(item, dict) and _s(item.get("name"))
        ],
        "education": [
            {
                "degree": _s(item.get("degree"), 255),
                "institution": _s(item.get("institution"), 255),
                "specialization": _s(item.get("specialization"), 255),
                "start_year": _s(item.get("start_year"), 8),
                "end_year": _s(item.get("end_year"), 8),
            }
            for item in (data.get("education") or [])[:6]
            if isinstance(item, dict) and (_s(item.get("degree")) or _s(item.get("institution")))
        ],
        "certifications": _list(data.get("certifications"), 15),
        "achievements": _list(data.get("achievements"), 15),
    }
    if not cv["name"]:
        raise ValueError("CV needs a name.")
    return cv


def _dates(start: str, end: str) -> str:
    return " – ".join(part for part in (start, end) if part)


def _education_line(item: dict[str, str]) -> tuple[str, str]:
    title = ", ".join(part for part in (item["degree"], item["specialization"]) if part)
    return title, " · ".join(part for part in (item["institution"], _dates(item["start_year"], item["end_year"])) if part)


def filename_for(cv: dict[str, Any], job_title: str, extension: str) -> str:
    def clean(value: str) -> str:
        return re.sub(r"[^A-Za-z0-9]+", "_", value).strip("_")

    # Keep the filename short: name + first words of the job title (cut at a word) + CV.
    title = clean(re.split(r"[(,|\-–]", job_title or "")[0])
    if len(title) > 40:
        title = title[:40].rsplit("_", 1)[0]
    return "_".join(part for part in (clean(cv.get("name") or "")[:40], title, "CV") if part) + f".{extension}"


# --- DOCX ---------------------------------------------------------------------------------


def to_docx(cv: dict[str, Any]) -> bytes:
    document = Document()
    for section in document.sections:
        section.top_margin = section.bottom_margin = Pt(42)
        section.left_margin = section.right_margin = Pt(50)
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(2)

    def heading(text: str):
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_before = Pt(10)
        paragraph.paragraph_format.space_after = Pt(3)
        run = paragraph.add_run(text.upper())
        run.bold = True
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0x1E, 0x40, 0xAF)

    def bullet(text: str):
        document.add_paragraph(text, style="List Bullet")

    name = document.add_paragraph()
    name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = name.add_run(cv["name"])
    run.bold = True
    run.font.size = Pt(20)
    if cv.get("headline"):
        headline = document.add_paragraph(cv["headline"])
        headline.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact = " | ".join(cv.get("contact", {}).values())
    if contact:
        line = document.add_paragraph(contact)
        line.alignment = WD_ALIGN_PARAGRAPH.CENTER

    if cv.get("summary"):
        heading("Professional Summary")
        document.add_paragraph(cv["summary"])
    if cv.get("skills"):
        heading("Skills")
        document.add_paragraph(", ".join(cv["skills"]))
    if cv.get("experience"):
        heading("Experience")
        for item in cv["experience"]:
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.space_before = Pt(4)
            title = paragraph.add_run(" – ".join(part for part in (item["designation"], item["company"]) if part))
            title.bold = True
            dates = _dates(item["start_date"], item["end_date"])
            if dates:
                paragraph.add_run(f"   {dates}").italic = True
            for line in item["bullets"]:
                bullet(line)
    if cv.get("projects"):
        heading("Projects")
        for item in cv["projects"]:
            paragraph = document.add_paragraph()
            paragraph.add_run(item["name"]).bold = True
            if item["technologies"]:
                paragraph.add_run(f"  ({', '.join(item['technologies'])})").italic = True
            if item["description"]:
                bullet(item["description"])
    if cv.get("education"):
        heading("Education")
        for item in cv["education"]:
            title, detail = _education_line(item)
            paragraph = document.add_paragraph()
            paragraph.add_run(title).bold = True
            if detail:
                paragraph.add_run(f"  —  {detail}")
    if cv.get("certifications"):
        heading("Certifications")
        for line in cv["certifications"]:
            bullet(line)
    if cv.get("achievements"):
        heading("Achievements")
        for line in cv["achievements"]:
            bullet(line)

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


# --- PDF ----------------------------------------------------------------------------------

PDF_CSS = """
* { font-family: sans-serif; }
body { font-size: 10pt; color: #111827; }
h1 { font-size: 19pt; text-align: center; margin: 0; }
.headline { text-align: center; font-size: 11pt; margin: 2pt 0; color: #1f2937; }
.contact { text-align: center; font-size: 9pt; color: #374151; margin-bottom: 4pt; }
h2 { font-size: 10.5pt; color: #1e40af; margin: 10pt 0 3pt 0; border-bottom: 1px solid #c7d2fe; }
p { margin: 0 0 3pt 0; }
.role { font-weight: bold; margin-top: 5pt; }
.dates { font-weight: normal; font-style: italic; color: #4b5563; }
ul { margin: 0 0 2pt 0; padding-left: 14pt; }
li { margin: 0 0 1.5pt 0; }
"""


def _cv_html(cv: dict[str, Any]) -> str:
    e = html.escape
    parts = [f"<h1>{e(cv['name'])}</h1>"]
    if cv.get("headline"):
        parts.append(f"<p class='headline'>{e(cv['headline'])}</p>")
    contact = " | ".join(cv.get("contact", {}).values())
    if contact:
        parts.append(f"<p class='contact'>{e(contact)}</p>")
    if cv.get("summary"):
        parts.append(f"<h2>PROFESSIONAL SUMMARY</h2><p>{e(cv['summary'])}</p>")
    if cv.get("skills"):
        parts.append(f"<h2>SKILLS</h2><p>{e(', '.join(cv['skills']))}</p>")
    if cv.get("experience"):
        parts.append("<h2>EXPERIENCE</h2>")
        for item in cv["experience"]:
            title = " – ".join(part for part in (item["designation"], item["company"]) if part)
            dates = _dates(item["start_date"], item["end_date"])
            parts.append(f"<p class='role'>{e(title)} <span class='dates'>&nbsp; {e(dates)}</span></p>")
            if item["bullets"]:
                parts.append("<ul>" + "".join(f"<li>{e(line)}</li>" for line in item["bullets"]) + "</ul>")
    if cv.get("projects"):
        parts.append("<h2>PROJECTS</h2>")
        for item in cv["projects"]:
            tech = f" <span class='dates'>({e(', '.join(item['technologies']))})</span>" if item["technologies"] else ""
            parts.append(f"<p class='role'>{e(item['name'])}{tech}</p>")
            if item["description"]:
                parts.append(f"<ul><li>{e(item['description'])}</li></ul>")
    if cv.get("education"):
        parts.append("<h2>EDUCATION</h2>")
        for item in cv["education"]:
            title, detail = _education_line(item)
            parts.append(f"<p><b>{e(title)}</b>{' — ' + e(detail) if detail else ''}</p>")
    for key, label in (("certifications", "CERTIFICATIONS"), ("achievements", "ACHIEVEMENTS")):
        if cv.get(key):
            parts.append(f"<h2>{label}</h2><ul>" + "".join(f"<li>{e(line)}</li>" for line in cv[key]) + "</ul>")
    return "<body>" + "".join(parts) + "</body>"


def to_pdf(cv: dict[str, Any]) -> bytes:
    import fitz  # PyMuPDF

    page_rect = fitz.paper_rect("a4")
    content_rect = page_rect + (40, 36, -40, -36)
    story = fitz.Story(html=_cv_html(cv), user_css=PDF_CSS)
    buffer = BytesIO()
    writer = fitz.DocumentWriter(buffer)
    more = True
    while more:
        device = writer.begin_page(page_rect)
        more, _ = story.place(content_rect)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()
