"""Word versions of the JGR: Oceans submission, from the same content as make_manuscript.py:
  docs/manuscript/agu/manuscript.docx              main text (AGU layout: running head, line numbers, 12 pt, 1.5 spacing)
  docs/manuscript/agu/supporting_information.docx  Supporting Information
  python docs/manuscript/make_agu_docx.py        (needs reportlab and python-docx)
"""
import os, re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, Mm

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "agu")
os.makedirs(OUT, exist_ok=True)

src = open(os.path.join(HERE, "make_manuscript.py"), encoding="utf-8").read()
src = src[:src.index("out = os.path.join(HERE")]
ns = {"__file__": os.path.join(HERE, "make_manuscript.py"), "__name__": "agu"}
exec(compile(src, "make_manuscript.py", "exec"), ns)
from reportlab.platypus import Paragraph, Table, KeepTogether, Image, PageBreak

FONT = "Times New Roman"


def runs(par, t, size=None, bold=False, italic=False):
    """reportlab mini-markup (<b> <i> <super> <sub> <br/>, &amp; &lt; &gt;) -> runs of a Word paragraph"""
    base = {"b": bold, "i": italic, "super": False, "sub": False}
    st = dict(base)
    for tok in re.split(r"(<[^>]+>)", t):
        if not tok:
            continue
        m = re.fullmatch(r"<(/?)(\w+)\s*/?>", tok)
        if m:
            if m.group(2) == "br":
                par.add_run().add_break()
            elif m.group(2) in st:
                st[m.group(2)] = not m.group(1) or base[m.group(2)]
            continue
        r = par.add_run(tok.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))
        r.bold, r.italic = st["b"], st["i"]
        r.font.superscript, r.font.subscript = st["super"], st["sub"]
        if size:
            r.font.size = Pt(size)
    return par


def new_doc():
    d = Document()
    stl = d.styles["Normal"]
    stl.font.name = FONT
    stl.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    stl.font.size = Pt(12)
    pf = stl.paragraph_format
    pf.line_spacing, pf.space_after, pf.space_before = 1.5, Pt(0), Pt(0)
    for name, size, italic in (("Heading 1", 12, False), ("Heading 2", 12, True)):
        h = d.styles[name]
        h.font.name, h.font.size, h.font.bold, h.font.italic = FONT, Pt(size), True, italic
        h.font.color.rgb = None
        rf = h.element.rPr.rFonts
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rf.attrib.pop(qn(a), None)
        rf.set(qn("w:ascii"), FONT); rf.set(qn("w:hAnsi"), FONT)
        h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(12), Pt(6)
        h.paragraph_format.keep_with_next = True
    sec = d.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    for side in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
        setattr(sec, side, Cm(2.5))
    ln = OxmlElement("w:lnNumType")   # continuous line numbers, as the AGU template has
    ln.set(qn("w:countBy"), "1"); ln.set(qn("w:restart"), "continuous"); ln.set(qn("w:distance"), "360")
    sec._sectPr.append(ln)
    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    runs(hp, "manuscript submitted to <i>JGR: Oceans</i>", size=10)
    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.add_run("–")
    r = fp.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar"); el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText"); el.set(qn("xml:space"), "preserve"); el.text = text
        r._r.append(el)
    fp.add_run("–")
    return d


def body(d, t, indent=True):
    p = runs(d.add_paragraph(), t)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.8)
    return p


def caption(d, t):
    p = runs(d.add_paragraph(), t, size=10)
    p.paragraph_format.line_spacing = 1.15
    p.paragraph_format.space_after = Pt(10)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def border(cell, sides):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for s in sides:
        e = OxmlElement(f"w:{s}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "8"); e.set(qn("w:color"), "000000")
        b.append(e)
    tcPr.append(b)


def table(d, tbl, cap):
    caption(d, cap).paragraph_format.keep_with_next = True   # AGU: table captions above the table
    rows = [[c.text if isinstance(c, Paragraph) else str(c) for c in r] for r in tbl._cellvalues]
    t = d.add_table(rows=len(rows), cols=len(rows[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tot = sum(tbl._colWidths)
    widths = [Cm(16.0 * w / tot) for w in tbl._colWidths]
    for i, r in enumerate(rows):
        for j, txt in enumerate(r):
            c = t.cell(i, j)
            c.width = widths[j]
            p = c.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.first_line_indent = None
            p.paragraph_format.keep_with_next = i < len(rows) - 1   # keep the table on one page
            runs(p, txt, size=9, bold=(i == 0))
            sides = (["top", "bottom"] if i == 0 else []) + (["bottom"] if i == len(rows) - 1 else [])
            if sides:
                border(c, sides)
    d.add_paragraph()


def figure(d, kt):
    img = next(f for f in kt._content if isinstance(f, Image))
    cap = next(f for f in kt._content if isinstance(f, Paragraph))
    p = d.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    width = min(img.drawWidth / 72.27 * 25.4, 160)   # mm
    p.add_run().add_picture(os.path.join(HERE, os.path.basename(img.filename)), width=Mm(width))
    caption(d, cap.text)


# --- split the reportlab story into front matter, main text and SI -------------------------------------------
main, si, cur = [], [], None
cur = main
title, authors, kp, corr = "", [], [], ""
elems = ns["s"]
i = 0
while i < len(elems):
    e = elems[i]
    if isinstance(e, PageBreak):
        cur = si
    elif isinstance(e, KeepTogether):
        cur.append(("fig", e))
    elif isinstance(e, Table):
        cap = elems[i + 1]
        assert isinstance(cap, Paragraph) and cap.text.lstrip().startswith("<b>Table"), "table without caption"
        cur.append(("tab", e, cap.text)); i += 1
    elif isinstance(e, Paragraph):
        st, t = e.style.name, e.text
        if st == "t":
            title = t
        elif st == "c":
            if t.startswith("Corresponding author"):
                corr = t
            else:
                authors.append(t)
        elif st in ("note",):
            pass
        elif st == "bl":
            kp.append(t)
        elif st == "h1":
            if re.sub(r"^\d+\s+", "", t) not in ("Key Points", "Supporting Information"):
                cur.append(("h1", t))
        elif st == "h2":
            cur.append(("h2", t))
        elif st == "ref":
            cur.append(("ref", t))
        elif st == "cap":
            raise ValueError("caption without table: " + t[:60])
        else:
            cur.append(("p", t))
    i += 1


def emit(d, items):
    prev = None
    for it in items:
        k = it[0]
        if k == "h1":
            d.add_heading(it[1], level=1)
        elif k == "h2":
            d.add_heading(it[1], level=2)
        elif k == "p":
            body(d, it[1], indent=prev == "p")
        elif k == "ref":
            p = runs(d.add_paragraph(), it[1], size=11)
            p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.8), Cm(-0.8)
        elif k == "fig":
            figure(d, it[1])
        elif k == "tab":
            table(d, it[1], it[2])
        prev = k


def front(d, heading):
    p = runs(d.add_paragraph(), heading, size=14, bold=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(12)
    for a in authors:
        q = runs(d.add_paragraph(), a)
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER


d = new_doc()
front(d, title)
runs(d.add_paragraph(), corr).alignment = WD_ALIGN_PARAGRAPH.CENTER   # AGU template: below the affiliations
d.add_paragraph()
runs(d.add_paragraph(), "<b>Key Points:</b>")
for k in kp:
    p = runs(d.add_paragraph(style="List Bullet"), k)
d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
emit(d, main)
d.save(os.path.join(OUT, "manuscript.docx"))

d = new_doc()
front(d, f"Supporting Information for “{title}”")
d.add_heading("Contents of this file", level=1)
body(d, "Figures S1 to S2; Tables S1 to S4.", indent=False)
d.add_heading("Introduction", level=1)
body(d, "The figures and tables below support Section 3 of the main text: an example eddy section, the full-year salinity "
        "verification, the layer strengths, the robustness tests of the strength differences, the coupling of surface and "
        "subsurface errors and the steric consistency test. They use the same data and methods as the main text.", indent=False)
emit(d, si)
d.save(os.path.join(OUT, "supporting_information.docx"))
for n in ("manuscript", "supporting_information"):
    print(os.path.join(OUT, n + ".docx"))
