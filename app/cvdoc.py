"""CV structure and PDFs.

An uploaded Word or text CV is read as simple HTML (a name heading, section headings, job lines,
paragraphs and bullet lists), which "Download as PDF" lays out as a clean, readable CV.
"""

import io
import re
from html import escape
from pathlib import Path

import mammoth
from bs4 import BeautifulSoup, NavigableString
from fpdf import FPDF


# Only these tags survive; every attribute is dropped. Pages never carry scripts, links or styles.
ALLOWED_TAGS = {"h1", "h2", "h3", "p", "ul", "ol", "li", "b", "strong", "i", "em", "u", "br"}
BLOCK_TAGS = ("h1", "h2", "h3", "p", "li")
BULLET = re.compile(r"^\s*[•●▪◦‣∙·\-–—*]\s+")
SECTION_WORDS = re.compile(
    r"^(professional\s+)?(summary|profile|objective|experience|work experience|work history|employment( history)?|"
    r"education|skills|technical skills|key skills|certifications?|licenses?( and certifications)?|projects|languages|"
    r"volunteer( experience)?|awards|achievements|references|training|qualifications|core competencies|interests)\s*:?$",
    re.I,
)


# ---------- from files to HTML ----------

def html_from_upload(filename: str, data: bytes, text: str) -> str:
    suffix = Path(filename).suffix.lower()
    try:
        if suffix == ".docx":
            html = _from_docx(data)
        else:
            html = html_from_text(text)
    except Exception:
        # A file that reads as text but not as structure still gets a usable page.
        html = html_from_text(text)
    return normalize(html) if html_to_text(html).strip() else html_from_text(text)


def normalize(html: str) -> str:
    """One name heading at the top, section headings below it, and fully bold lines as job lines."""
    soup = BeautifulSoup(html, "html.parser")
    seen_name = False
    for tag in soup.find_all(["h1", "h2", "h3", "p"]):
        if tag.name == "h1":
            if seen_name:
                tag.name = "h2"
            seen_name = True
        elif tag.name == "h2" and not seen_name:
            tag.name = "h1"
            seen_name = True
        elif tag.name == "p":
            strong = [c for c in tag.contents if not (isinstance(c, NavigableString) and not c.strip())]
            if len(strong) == 1 and getattr(strong[0], "name", None) in ("strong", "b"):
                strong[0].unwrap()
                tag.name = "h3"
    return str(soup)


def html_from_text(text: str) -> str:
    out, items, first = [], [], True

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{escape(i)}</li>" for i in items) + "</ul>")
            items.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush()
            continue
        if first:
            flush()
            out.append(f"<h1>{escape(line)}</h1>")
            first = False
        elif BULLET.match(line):
            items.append(BULLET.sub("", line))
        elif _looks_like_section(line):
            flush()
            out.append(f"<h2>{escape(line.rstrip(':'))}</h2>")
        else:
            flush()
            out.append(f"<p>{escape(line)}</p>")
    flush()
    return "".join(out)


def _looks_like_section(line: str) -> bool:
    words = line.split()
    return bool(SECTION_WORDS.match(line)) or (len(words) <= 4 and line.isupper() and any(c.isalpha() for c in line))


def _from_docx(data: bytes) -> str:
    result = mammoth.convert_to_html(io.BytesIO(data), style_map="p[style-name='Title'] => h1:fresh")
    html = sanitize(result.value)
    soup = BeautifulSoup(html, "html.parser")
    # Many CVs are plain paragraphs: promote the first line to the name and short caps lines to headings.
    first = soup.find(BLOCK_TAGS)
    if first is not None and first.name == "p":
        first.name = "h1"
    for p in soup.find_all("p"):
        text = p.get_text(" ", strip=True)
        if text and _looks_like_section(text):
            p.name = "h2"
    return str(soup)


# ---------- cleaning and reading ----------

def sanitize(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")
    for tag in soup.find_all(["script", "style", "img", "table", "iframe", "object"]):
        if tag.name == "table":
            # Table cells become paragraphs; layout tables are common in CV templates.
            cells = [c.get_text(" ", strip=True) for c in tag.find_all(["td", "th"])]
            tag.replace_with(BeautifulSoup("".join(f"<p>{escape(c)}</p>" for c in cells if c), "html.parser"))
        else:
            tag.decompose()
    for tag in soup.find_all(True):
        if tag.name not in ALLOWED_TAGS:
            if tag.name in ("div", "section", "h4", "h5", "h6"):
                tag.name = "p" if tag.name == "div" else "h3"
                tag.attrs = {}
            else:
                tag.unwrap()
                continue
        tag.attrs = {}
    # Browsers sometimes put a new list inside a paragraph or heading; lists belong on their own.
    for tag in soup.find_all(["p", "h1", "h2", "h3"]):
        if tag.find(["ul", "ol"]):
            tag.unwrap()
    for tag in soup.find_all(["p", "h1", "h2", "h3", "li"]):
        if not tag.get_text(strip=True) and not tag.find("br"):
            tag.decompose()
    return str(soup).strip()


def html_to_text(html: str) -> str:
    """The plain text the AI reads: one line per block, bullets as dashes."""
    soup = BeautifulSoup(html or "", "html.parser")
    lines = []
    for tag in soup.find_all(BLOCK_TAGS):
        if tag.find_parent(BLOCK_TAGS):
            continue
        text = re.sub(r"[ \t\xa0]+", " ", tag.get_text(" ")).strip()
        if not text:
            continue
        if tag.name == "h2" and lines:
            lines.append("")
        lines.append(f"- {text}" if tag.name == "li" else text)
    loose = "".join(str(n) for n in soup.contents if isinstance(n, NavigableString)).strip()
    if loose:
        lines.append(loose)
    return "\n".join(lines).strip()


# ---------- PDF of the edited page ----------

FONT_FILES = [
    ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf", "C:/Windows/Fonts/calibrii.ttf", "C:/Windows/Fonts/calibriz.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
     "/System/Library/Fonts/Supplemental/Arial Italic.ttf", "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"),
]
ACCENT = (34, 50, 126)


def _inline(tag) -> str:
    """Bold, italic and underline as fpdf2 markdown; everything else as plain text."""
    out = []
    for node in tag.children:
        if isinstance(node, NavigableString):
            out.append(str(node).replace("**", "*").replace("__", "_").replace("--", "–"))
        elif node.name == "br":
            out.append("\n")
        else:
            inner = _inline(node)
            mark = {"b": "**", "strong": "**", "i": "__", "em": "__", "u": "--"}.get(node.name, "")
            out.append(f"{mark}{inner}{mark}" if inner.strip() and mark else inner)
    return re.sub(r"[ \t\xa0]+", " ", "".join(out))


def cv_pdf(html: str) -> bytes:
    pdf = FPDF(format="Letter")
    left = right = 18
    pdf.set_margins(left, 15, right)
    pdf.set_auto_page_break(True, margin=15)
    pdf.add_page()
    files = next((f for f in FONT_FILES if all(Path(p).exists() for p in f)), None)
    if files:
        for style, path in zip(("", "B", "I", "BI"), files):
            pdf.add_font("CV", style, path)
        family, fix = "CV", (lambda t: t)
    else:
        family = "Helvetica"
        fix = lambda t: t.encode("latin-1", "replace").decode("latin-1")
    width = pdf.w - left - right
    ink = (30, 30, 30)

    soup = BeautifulSoup(html, "html.parser")
    blocks = [t for t in soup.find_all(BLOCK_TAGS) if not t.find_parent(BLOCK_TAGS)]
    previous = None
    for tag in blocks:
        text = fix(_inline(tag).strip())
        if not text:
            continue
        if tag.name == "h1":
            pdf.set_font(family, "B", 21)
            pdf.set_text_color(*ACCENT)
            pdf.multi_cell(width, 9, text.replace("**", ""), align="C", new_x="LMARGIN", new_y="NEXT")
        elif tag.name == "p" and previous == "h1":
            # The line under the name is the contact line.
            pdf.set_font(family, "", 9.5)
            pdf.set_text_color(90, 90, 90)
            pdf.multi_cell(width, 4.8, text, align="C", markdown=True, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1)
            continue  # keeps "previous" as h1, so a second contact line is centered too
        elif tag.name == "h2":
            pdf.ln(4)
            pdf.set_font(family, "B", 11)
            pdf.set_text_color(*ACCENT)
            pdf.cell(width, 6, text.replace("**", "").upper(), new_x="LMARGIN", new_y="NEXT")
            pdf.set_draw_color(*ACCENT)
            pdf.set_line_width(0.35)
            pdf.line(left, pdf.get_y() + 0.3, left + width, pdf.get_y() + 0.3)
            pdf.ln(2.2)
        elif tag.name == "h3":
            pdf.ln(1.6)
            pdf.set_font(family, "B", 10.5)
            pdf.set_text_color(*ink)
            pdf.multi_cell(width, 5.2, text.replace("**", ""), new_x="LMARGIN", new_y="NEXT")
        elif tag.name == "li":
            pdf.set_font(family, "", 10.5)
            pdf.set_text_color(*ACCENT)
            y = pdf.get_y()
            pdf.set_xy(left + 2, y)
            pdf.cell(4, 5.2, "•")
            pdf.set_text_color(*ink)
            pdf.set_xy(left + 6, y)
            pdf.multi_cell(width - 6, 5.2, text, markdown=True, new_x="LMARGIN", new_y="NEXT")
        else:
            pdf.set_font(family, "", 10.5)
            pdf.set_text_color(*ink)
            pdf.multi_cell(width, 5.2, text, markdown=True, new_x="LMARGIN", new_y="NEXT")
            pdf.ln(1.2)
        previous = tag.name
    return bytes(pdf.output())
