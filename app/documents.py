"""Reading CVs from uploaded files, and writing cover letters as Word, PDF and text files."""

import io
import logging
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from fpdf import FPDF
from pypdf import PdfReader

MAX_RESUME_CHARS = 30_000

# fontTools prints harmless notes while fitting fonts into PDFs.
logging.getLogger("fontTools").setLevel(logging.ERROR)


class DocumentError(Exception):
    pass


def extract_resume_text(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        try:
            reader = PdfReader(io.BytesIO(data))
            text = "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            raise DocumentError("We couldn't open this PDF. Try saving it again, or upload a Word file.") from e
        if len(text.strip()) < 200:
            raise DocumentError(
                "We couldn't read any text in this PDF. It may be a scanned image. "
                "Upload a Word version, or paste your CV text instead."
            )
    elif suffix == ".docx":
        try:
            doc = Document(io.BytesIO(data))
        except Exception as e:
            raise DocumentError("We couldn't open this Word file. Try saving it again as .docx.") from e
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text for cell in row.cells))
        text = "\n".join(parts)
    elif suffix in (".txt", ".md"):
        text = data.decode("utf-8", errors="replace")
    elif suffix == ".doc":
        raise DocumentError("Old Word files (.doc) aren't supported. In Word, choose Save As and pick .docx.")
    else:
        raise DocumentError("Upload your CV as a PDF, a Word file (.docx), or a text file.")

    text = "\n".join(line.rstrip() for line in text.splitlines()).strip()
    if not text:
        raise DocumentError("This file looks empty.")
    return text[:MAX_RESUME_CHARS]


WORK_AUTH = {
    "citizen": "U.S. Citizen",
    "green_card": "U.S. Permanent Resident",
    "authorized": "Authorized to work in the U.S.",
}

DEFAULT_STYLE = {"font": "modern", "accent": "#3B5BDB", "layout": "left", "size": 11, "show_header": True, "show_date": True,
                 "show_headline": True, "show_rule": True, "show_extras": True}

# Word font names, and the TrueType files the PDF writer can use for each style.
# The first pair of files found is used; Windows, Linux and macOS paths are listed.
FONTS = {
    "classic": ("Georgia", [
        ("C:/Windows/Fonts/georgia.ttf", "C:/Windows/Fonts/georgiab.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Georgia.ttf", "/System/Library/Fonts/Supplemental/Georgia Bold.ttf"),
    ]),
    "modern": ("Calibri", [
        ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]),
    "clean": ("Arial", [
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]),
}
FALLBACK_FONTS = [
    ("C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/segoeuib.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
]
BUILTIN_FONTS = {"classic": "Times", "modern": "Helvetica", "clean": "Helvetica"}
LATIN1_SWAPS = {"\u2013": "-", "\u2014": "-", "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2022": "-", "\u2026": "...", "\u00b7": "-"}


def letter_header(profile: dict) -> dict:
    """Everything that goes above the letter body, already formatted."""
    style = {**DEFAULT_STYLE, **(profile.get("letter_style") or {})}
    place = ", ".join(v for v in (profile.get("city"), profile.get("state")) if v)
    contact = " · ".join(v for v in (profile.get("email"), profile.get("phone"), place, profile.get("linkedin")) if v)
    extras = [WORK_AUTH.get(profile.get("work_auth") or "", "")]
    if profile.get("clearance"):
        extras.append(f"{profile['clearance']} clearance")
    if profile.get("relocate"):
        extras.append("Open to relocation")
    if not style["show_header"]:
        # The letter starts with the date, or straight with "Dear ...".
        style = {**style, "show_rule": False}
        return {"style": style, "name": "", "headline": "", "contact": "", "extras": "",
                "date": date.today().strftime("%B %d, %Y").replace(" 0", " ") if style["show_date"] else ""}
    return {
        "style": style,
        "name": profile.get("name") or "",
        "headline": (profile.get("headline") or "") if style["show_headline"] else "",
        "contact": contact,
        "extras": " · ".join(e for e in extras if e) if style["show_extras"] else "",
        "date": date.today().strftime("%B %d, %Y").replace(" 0", " ") if style["show_date"] else "",
    }


def _paragraphs(body: str) -> list[str]:
    return [p.strip() for p in body.strip().split("\n\n") if p.strip()]


def _rgb(hex_color: str) -> tuple[int, int, int]:
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))


def letter_docx(profile: dict, body: str) -> bytes:
    head = letter_header(profile)
    style = head["style"]
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = FONTS[style["font"]][0]
    normal.font.size = Pt(style["size"])
    align = WD_ALIGN_PARAGRAPH.CENTER if style["layout"] == "center" else WD_ALIGN_PARAGRAPH.LEFT

    def line(text, size=None, bold=False, color=None, after=0):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        run = p.add_run(text)
        run.bold = bold
        if size:
            run.font.size = Pt(size)
        if color:
            run.font.color.rgb = RGBColor(*color)
        return p

    if head["name"]:
        line(head["name"], size=style["size"] + 6, bold=True, color=_rgb(style["accent"]), after=1)
    if head["headline"]:
        line(head["headline"], size=style["size"] + 0.5, color=(70, 70, 70), after=1)
    if head["contact"]:
        line(head["contact"], size=style["size"] - 1.5, color=(95, 95, 95), after=1)
    if head["extras"]:
        line(head["extras"], size=style["size"] - 1.5, color=(95, 95, 95), after=1)
    if style["show_header"]:
        rule = line("", after=12)
        if style["show_rule"]:
            border = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            for key, value in (("val", "single"), ("sz", "8"), ("space", "1"), ("color", style["accent"][1:])):
                bottom.set(qn(f"w:{key}"), value)
            border.append(bottom)
            rule._p.get_or_add_pPr().append(border)
    if head["date"]:
        date_line = line(head["date"], after=10)
        date_line.alignment = WD_ALIGN_PARAGRAPH.LEFT

    for paragraph in _paragraphs(body):
        p = doc.add_paragraph(paragraph)
        p.paragraph_format.space_after = Pt(8)

    out = io.BytesIO()
    doc.save(out)
    return out.getvalue()


def letter_pdf(profile: dict, body: str) -> bytes:
    head = letter_header(profile)
    style = head["style"]
    size = style["size"]
    pdf = FPDF(format="Letter")
    pdf.set_margins(25, 22, 25)
    pdf.set_auto_page_break(True, margin=22)
    pdf.add_page()

    files = next(((r, b) for r, b in FONTS[style["font"]][1] if Path(r).exists() and Path(b).exists()), None)
    if files:
        # A Unicode font, so names like "Əli" or "Zoë" print correctly.
        pdf.add_font("Letter", "", files[0])
        pdf.add_font("Letter", "B", files[1])
        family, fix = "Letter", (lambda t: t)
        # Some fonts (Georgia) lack letters like "Ə"; those are drawn with a wider-coverage font.
        backup = next((pair for pair in FALLBACK_FONTS if Path(pair[0]).exists() and Path(pair[1]).exists()), None)
        if backup and backup != files:
            pdf.add_font("Backup", "", backup[0])
            pdf.add_font("Backup", "B", backup[1])
            pdf.set_fallback_fonts(["Backup"])
    else:
        # Built-in fonts only cover Latin-1, so swap typographic characters for plain ones.
        family = BUILTIN_FONTS[style["font"]]
        fix = lambda t: "".join(LATIN1_SWAPS.get(c, c) for c in t).encode("latin-1", "replace").decode("latin-1")

    align = "C" if style["layout"] == "center" else "L"

    def line(text, pt, bold=False, color=(30, 30, 30), gap=0.0):
        pdf.set_font(family, "B" if bold else "", pt)
        pdf.set_text_color(*color)
        pdf.multi_cell(0, pt * 0.47, fix(text), align=align, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(gap)

    if head["name"]:
        line(head["name"], size + 6, bold=True, color=_rgb(style["accent"]), gap=0.8)
    if head["headline"]:
        line(head["headline"], size + 0.5, color=(70, 70, 70), gap=0.6)
    if head["contact"]:
        line(head["contact"], size - 1.5, color=(95, 95, 95), gap=0.4)
    if head["extras"]:
        line(head["extras"], size - 1.5, color=(95, 95, 95))
    if style["show_header"]:
        y = pdf.get_y() + 3
        if style["show_rule"]:
            pdf.set_draw_color(*_rgb(style["accent"]))
            pdf.set_line_width(0.5)
            pdf.line(pdf.l_margin, y, pdf.w - pdf.r_margin, y)
        pdf.set_y(y + 7)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font(family, "", size)
    if head["date"]:
        pdf.cell(0, size * 0.5, head["date"], new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)
    for paragraph in _paragraphs(body):
        pdf.multi_cell(0, size * 0.51, fix(paragraph), new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3.5)
    return bytes(pdf.output())


def letter_txt(profile: dict, body: str) -> bytes:
    head = letter_header(profile)
    top = [v for v in (head["name"], head["headline"], head["contact"], head["extras"]) if v]
    if head["date"]:
        top.append(head["date"] if not top else f"\n{head['date']}")
    start = "\n".join(top) + "\n\n" if top else ""
    return f"{start}{body.strip()}\n".encode("utf-8")
