"""Build the JGR: Oceans submission files from the same content as make_manuscript.py:
  docs/manuscript/agu/manuscript.tex (+ .pdf)   main text in the layout of the AGU journal template
  docs/manuscript/agu/supporting_information.tex (+ .pdf)   Supporting Information (separate file, as AGU requires)
AGU template layout reproduced with standard packages (the official agujournal2019 class could not be downloaded):
running head "manuscript submitted to JGR: Oceans", continuous line numbers, 12 pt, 1.5 spacing, section order
Key Points - Abstract - Plain Language Summary - text - Open Research - Conflict of Interest - Acknowledgments - References.
  python docs/manuscript/make_agu_latex.py        (needs reportlab and xelatex)
"""
import os, re, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "agu")
os.makedirs(OUT, exist_ok=True)

# run the manuscript builder up to the point where it would write the reportlab PDF, then walk its flowables
src = open(os.path.join(HERE, "make_manuscript.py"), encoding="utf-8").read()
src = src[:src.index("out = os.path.join(HERE")]
ns = {"__file__": os.path.join(HERE, "make_manuscript.py"), "__name__": "agu"}
exec(compile(src, "make_manuscript.py", "exec"), ns)
from reportlab.platypus import Paragraph, Table, KeepTogether, Image, PageBreak

SPECIAL = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_\allowbreak{}", "{": r"\{",
           "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
TAGS = {"b": r"\textbf{", "i": r"\textit{", "super": r"\textsuperscript{", "sub": r"\textsubscript{"}


def tex(t):
    """reportlab mini-markup -> LaTeX"""
    t = t.replace("&amp;", "\x00AMP\x00").replace("&lt;", "<\x01").replace("&gt;", ">\x01")
    out = []
    for tok in re.split(r"(<[^>\x01]+>|https?://\S+?(?=[\s,;)]|$|\.(?:\s|$)))", t):
        if not tok:
            continue
        m = re.fullmatch(r"<(/?)(\w+)\s*/?>", tok)
        if m:
            name = m.group(2)
            if name == "br":
                out.append(r"\newline ")
            elif name in TAGS:
                out.append("}" if m.group(1) else TAGS[name])
            continue
        if re.match(r"https?://", tok):
            out.append(r"\url{" + tok + "}")
            continue
        tok = "".join(SPECIAL.get(c, c) for c in tok)
        out.append(tok)
    s = "".join(out).replace("\x00AMP\x00", r"\&").replace("<\x01", r"\textless{}").replace(">\x01", r"\textgreater{}")
    return s.replace(" - ", " -- ")


def caption_text(t, kind):
    m = re.match(r"\s*<b>(Figure|Table) (S?\d+)\.</b>\s*", t)
    assert m and m.group(1) == kind, t[:60]
    return tex(t[m.end():]), m.group(2)


def colspec(widths):
    tot = sum(widths)
    return "".join(r">{\raggedright\arraybackslash}p{%.3f\linewidth}" % (0.98 * w / tot - 0.012) for w in widths)


def table_tex(tbl, cap):
    rows = [[tex(c.text) if isinstance(c, Paragraph) else tex(str(c)) for c in r] for r in tbl._cellvalues]
    body = [r"\toprule", " & ".join(rf"\textbf{{{c}}}" for c in rows[0]) + r" \\", r"\midrule"]
    body += [" & ".join(r) + r" \\" for r in rows[1:]] + [r"\bottomrule"]
    text, _ = caption_text(cap, "Table")
    return "\n".join([r"\begin{table}[!htbp]", r"\centering\footnotesize\setlength{\tabcolsep}{3pt}", rf"\caption{{{text}}}",
                      rf"\begin{{tabular}}{{{colspec(tbl._colWidths)}}}", *body, r"\end{tabular}", r"\end{table}", ""])


def figure_tex(kt):
    img = next(f for f in kt._content if isinstance(f, Image))
    cap = next(f for f in kt._content if isinstance(f, Paragraph))
    text, _ = caption_text(cap.text, "Figure")
    name = os.path.basename(img.filename)
    width = min(img.drawWidth / 72.27 * 25.4, 165)   # mm
    return "\n".join([r"\begin{figure}[!htbp]", r"\centering", rf"\includegraphics[width={width:.0f}mm]{{../{name}}}",
                      rf"\caption{{{text}}}", r"\end{figure}", ""])


UNNUMBERED = {"Key Points", "Abstract", "Plain Language Summary", "Open Research", "Conflict of Interest",
              "Acknowledgments", "References", "Supporting Information"}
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
        cur.append(figure_tex(e))
    elif isinstance(e, Table):
        cap = elems[i + 1]
        assert isinstance(cap, Paragraph) and cap.text.lstrip().startswith("<b>Table"), "table without caption"
        cur.append(table_tex(e, cap.text)); i += 1
    elif isinstance(e, Paragraph):
        st, t = e.style.name, e.text
        if st == "t":
            title = tex(t)
        elif st == "c":
            if t.startswith("Corresponding author"):
                corr = tex(t)
            else:
                authors.append(tex(t))
        elif st == "note":
            pass
        elif st == "bl":
            kp.append(tex(t))
        elif st == "h1":
            name = re.sub(r"^\d+\s+", "", t)
            if name == "Key Points":
                pass
            elif name == "Supporting Information":
                pass
            elif name in UNNUMBERED:
                cur.append(rf"\section*{{{tex(name)}}}")
            else:
                cur.append(rf"\section{{{tex(name)}}}")
        elif st == "h2":
            cur.append(rf"\subsection{{{tex(re.sub(r'^[0-9.]+\s+', '', t))}}}")
        elif st == "ref":
            cur.append(r"\noindent\hangindent=1.5em " + tex(t) + "\n")
        elif st == "cap":
            raise ValueError("caption without table: " + t[:60])
        else:
            cur.append(tex(t) + "\n")
    i += 1

PRE = r"""\documentclass[12pt]{article}
\usepackage[a4paper,margin=2.5cm,headheight=15pt]{geometry}
\usepackage{fontspec}\setmainfont{Times New Roman}
\usepackage{graphicx,booktabs,array,setspace,lineno,fancyhdr,caption,enumitem}
\usepackage[hidelinks]{hyperref}\usepackage{xurl}
\captionsetup{font=small,labelfont=bf,labelsep=period,justification=justified,singlelinecheck=false}
\setlength{\parindent}{1.5em}\setlength{\parskip}{0pt}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}
\fancyhead[C]{\small manuscript submitted to \textit{JGR: Oceans}}\fancyfoot[C]{--\thepage--}
\onehalfspacing
\setlength{\emergencystretch}{3em}
"""
main_tex = PRE + r"""\begin{document}
\linenumbers
\begin{center}
{\Large\bfseries """ + title + r"""\par}\bigskip
""" + "\\\\\n".join(authors) + r"""\\[6pt]
""" + corr + r"""
\end{center}
\noindent\textbf{Key Points:}
\begin{itemize}[leftmargin=2em]
""" + "".join(rf"\item {k}" + "\n" for k in kp) + r"""\end{itemize}
\newpage
""" + "\n".join(main) + r"""
\end{document}
"""
si_tex = PRE + r"""\renewcommand{\thefigure}{S\arabic{figure}}\renewcommand{\thetable}{S\arabic{table}}
\begin{document}
\linenumbers
\begin{center}
{\large\bfseries Supporting Information for ``""" + title + r"""''\par}\bigskip
""" + "\\\\\n".join(authors) + r"""
\end{center}
\section*{Contents of this file}
Figures S1 to S2; Tables S1 to S4.
\section*{Introduction}
The figures and tables below support Section 3 of the main text: an example eddy section, the full-year salinity
verification, the layer strengths, the robustness tests of the strength differences, the coupling of surface and
subsurface errors and the steric consistency test. They use the same data and methods as the main text.
""" + "\n".join(si) + r"""
\end{document}
"""
for name, body in (("manuscript", main_tex), ("supporting_information", si_tex)):
    open(os.path.join(OUT, name + ".tex"), "w", encoding="utf-8").write(body)
    for _ in range(2):
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", name + ".tex"], cwd=OUT,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        print(r.stdout[-3000:]); raise SystemExit(f"{name}: xelatex failed")
    print(os.path.join(OUT, name + ".pdf"))
