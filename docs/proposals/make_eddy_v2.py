import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Cal", F + "calibri.ttf"))
pdfmetrics.registerFont(TTFont("CalB", F + "calibrib.ttf"))
pdfmetrics.registerFont(TTFont("CalI", F + "calibrii.ttf"))
pdfmetrics.registerFontFamily("Cal", normal="Cal", bold="CalB", italic="CalI", boldItalic="CalB")

INK = colors.HexColor("#1b2a3a")
ACC = colors.HexColor("#1f5f7a")
RULE = colors.HexColor("#c9d3dc")
TINT = colors.HexColor("#eef3f6")

body = ParagraphStyle("b", fontName="Cal", fontSize=10.5, leading=14, textColor=INK, spaceAfter=5)
small = ParagraphStyle("s", parent=body, fontSize=9, leading=11.5, spaceAfter=0)
cell = ParagraphStyle("c", parent=body, fontSize=9.2, leading=11.8, spaceAfter=0)
cellh = ParagraphStyle("ch", parent=cell, fontName="CalB", textColor=colors.white)
h1 = ParagraphStyle("h1", fontName="CalB", fontSize=17, leading=21, textColor=INK, spaceAfter=4)
sub = ParagraphStyle("sub", fontName="CalI", fontSize=10.5, leading=13, textColor=ACC, spaceAfter=10)
h2 = ParagraphStyle("h2", fontName="CalB", fontSize=12.5, leading=16, textColor=ACC, spaceBefore=9, spaceAfter=4)
box = ParagraphStyle("box", parent=body, fontName="CalB", fontSize=11.5, leading=15.5, spaceAfter=0)
bullet = ParagraphStyle("bl", parent=body, leftIndent=12, bulletIndent=2, spaceAfter=2)


def P(t, s=body):
    return Paragraph(t, s)


def B(t):
    return Paragraph(t, bullet, bulletText="•")


def table(rows, widths, header=True):
    data = [[P(c, cellh if (header and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, splitByRow=0)  # keep tables whole
    st = [("GRID", (0, 0), (-1, -1), 0.5, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
          ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), ACC))
    t.setStyle(TableStyle(st))
    return t


def callout(paras):
    t = Table([[paras]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TINT), ("LINEBEFORE", (0, 0), (0, -1), 3, ACC),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    return t


def footer(c, d):
    c.saveState()
    c.setFont("Cal", 8.5)
    c.setFillColor(colors.HexColor("#6b7b8a"))
    c.drawString(20 * mm, 12 * mm, "Draft research proposal - eddy forecasts from AI and physics-based systems")
    c.drawRightString(190 * mm, 12 * mm, f"Page {d.page}")
    c.restoreState()


s = []
s += [P("How strong are the eddies in AI ocean forecasts? A surface-to-subsurface comparison with physics-based forecasts and observations", h1),
      P("Draft proposal, target AGU (GRL or JGR: Oceans)", sub)]

s.append(P("1. Problem", h2))
s.append(P("Mesoscale eddies hold most of the ocean's kinetic energy and carry heat, salt and nutrients; their forecasts "
           "matter for navigation, fisheries, acoustics and search and rescue. AI forecast systems now report better eddy "
           "scores than numerical systems: WenHai-E2E reports a 10-day eddy hit rate of 69% against 41% for GLO12v4 "
           "(Zhang et al. 2026). The same study notes that its forecasts are smoother than numerical ones, and in weather "
           "prediction, machine-learning models have been found to under-represent mesoscale features (Bonavita 2024). "
           "Gridded RMSE cannot tell whether an eddy is in the wrong place or has the wrong strength, and eddy evaluations "
           "so far use surface sea level only, while an eddy's main heat and salt anomaly lies below the surface. How AI "
           "forecasts represent eddy strength, at the surface and below, has not been measured."))

s.append(P("2. Scientific question", h2))
s.append(callout([
    P("How does the strength of mesoscale eddies in AI ocean forecasts compare with that in physics-based forecasts "
      "and in observations, at the surface and below, once errors in eddy position are accounted for?", box),
    Spacer(1, 6),
    P("<b>What we measure.</b> For every forecast eddy matched to an observed eddy: the <b>strength ratio</b> = forecast "
      "strength / observed strength. Surface strength is the sea-level amplitude (satellite); subsurface strength is the "
      "temperature anomaly at the eddy core, 0-500 m (Argo profiles inside the eddy). A ratio of 1 matches observations; "
      "below 1 is weaker, above 1 is stronger. Position error is measured separately for the same pairs.", small),
    Spacer(1, 3),
    P("<b>How we decide.</b> AI and physics-based systems differ if the 95% bootstrap interval of the difference in "
      "mean strength ratio excludes zero; the sign of the difference gives the direction. The test is two-sided.", small)]))
s.append(Spacer(1, 6))
s.append(P("<b>Competing expectations.</b> (a) AI eddies are weaker than observed and than physics-based eddies, and the "
           "gap grows with lead time and depth, because training losses that minimise squared error favour smooth fields. "
           "(b) There is no systematic difference, because AI systems are trained on eddy-resolving reanalyses and already "
           "score high eddy hit rates. The study is designed to distinguish these."))

s.append(P("3. What exists and the gap", h2))
s.append(table([
    ["Work", "What it does", "What it leaves open"],
    ["WenHai-E2E (Science Advances 2026)", "Eddy hit rates and position, radius, amplitude errors; WenHai-E2E vs GLO12v4",
     "Two systems; surface only; strength not separated from position error"],
    ["Feature-based eddy verification of operational systems (Smith &amp; Fortin 2022; LICOM, EGU 2026)",
     "Match forecast and observed eddies; detection and location errors; LICOM links amplitude to location error",
     "Physics-based systems only; surface only"],
    ["AI ocean models with eddy scores: OceanLight (arXiv 2026), GLONET, XiHe, WenHai",
     "Detection scores (POD, FAR) across lead times, mostly against one system",
     "Strength bias and subsurface structure not examined"],
    ["ML weather models (Bonavita 2024, GRL)", "Find under-represented mesoscale features in ML weather forecasts",
     "Atmosphere, not ocean eddies"],
    ["Argo eddy composites (Chaigneau et al. 2011; Zhang et al. 2014)", "Subsurface structure of observed eddies",
     "Not used to verify forecast eddies"],
], [52 * mm, 62 * mm, 56 * mm]))
s.append(Spacer(1, 4))
s.append(P("Gap: published eddy verification measures whether and where eddies are forecast, at the surface. No study "
           "has compared eddy strength between AI and physics-based forecasts with position error held apart, or "
           "checked forecast eddies below the surface."))

s.append(KeepTogether([P("4. Method", h2),
    P("<b>No model is run.</b> Only forecasts already published by their producers are used."),
    table([
    ["Item", "Choice"],
    ["Forecast systems", "At least two AI systems (GLONET; XiHe and WenHai if OceanBench provides their forecasts) and "
     "at least one physics-based system (GLO12, RTOFS)"],
    ["Observed eddies", "Detected and tracked in gridded satellite sea level (DUACS) with an open algorithm "
     "(py-eddy-tracker); the same algorithm is applied to each forecast's sea surface height"],
    ["Subsurface truth", "Argo profiles inside observed eddies; all profiles after the forecast issue time are "
     "independent of the forecast"],
    ["Independent surface check", "Along-track altimeter sea level, not smoothed by gridding"],
    ["Region and period", "Kuroshio Extension (about 25-45N, 130-170E); one year in which all systems are available"],
    ["Lead times", "1-10 days"],
], [40 * mm, 130 * mm])]))
s.append(Spacer(1, 6))
s.append(P("<b>Steps.</b> (1) Match each forecast eddy to an observed eddy by centre distance and overlap. (2) For each "
           "matched pair, compute position error and the surface strength ratio. (3) For pairs with an Argo profile "
           "inside the observed eddy, compute the subsurface strength ratio at the eddy core; pool over the year and "
           "split by cyclonic and anticyclonic eddies. (4) Compare AI and physics-based systems by lead day and depth, "
           "with block-bootstrap intervals. (5) Report hit, miss and false-alarm rates and eddy kinetic energy as context."))

s.append(KeepTogether([P("5. Feasibility and risks", h2), table([
    ["Item", "Assessment", "Risk and fallback"],
    ["Forecast archives", "GLO12 (CMEMS), RTOFS (AWS Open Data), GLONET (EDITO), OceanBench",
     "Not yet confirmed that past forecasts for every issue date are kept. <b>Check first.</b> Minimum: one AI and one "
     "physics-based system"],
    ["Compute", "Regional subsets; eddy detection runs on a laptop", "Low"],
    ["Truth quality", "Gridded sea level smooths small eddies, which would bias the ratio",
     "Use eddies larger than ~50 km and 5 cm; check amplitudes with along-track data"],
    ["Subsurface sample", "Few Argo profiles fall inside eddies on a given day",
     "Pool over the year and composite by eddy type; if too few, enlarge region or add a year"],
], [30 * mm, 66 * mm, 74 * mm])]))

s.append(KeepTogether([P("6. Expected contribution", h2),
    P("A measured answer to how AI ocean forecasts represent eddy strength, at the surface and below, on the same "
      "eddies as physics-based systems. A difference shows where current AI training falls short and gives a test that "
      "new AI systems can be checked against; no difference shows that reported gains in eddy skill hold for strength "
      "as well as position."),
    Spacer(1, 4),
    P("Planned figures: (1) position error and surface strength ratio versus lead day, by system; (2) subsurface "
      "strength ratio versus depth, AI versus physics-based; (3) composite eddy cross-sections, forecast versus Argo; "
      "(4) example eddy in the Kuroshio Extension.")]))

s.append(P("7. Key references", h2))
refs = [
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, 12, eaeh9058.",
    "Chelton, D. B., Schlax, M. G., &amp; Samelson, R. M. (2011). Global observations of nonlinear mesoscale eddies. <i>Prog. Oceanogr.</i>, 91, 167-216.",
    "Pegliasco, C., et al. (2022). META3.1exp: a new global mesoscale eddy trajectory atlas derived from altimetry. <i>Earth Syst. Sci. Data</i>, 14, 1087-1107. <i>Version to be checked.</i>",
    "Chaigneau, A., et al. (2011). Vertical structure of mesoscale eddies in the eastern South Pacific Ocean: a composite analysis from altimetry and Argo profiling floats. <i>J. Geophys. Res.</i>, 116, C11025.",
    "Zhang, Z., Wang, W., &amp; Qiu, B. (2014). Oceanic mass transport by mesoscale eddies. <i>Science</i>, 345, 322-324.",
    "Bonavita, M. (2024). On some limitations of current machine learning weather prediction models. <i>Geophys. Res. Lett.</i>, 51, e2023GL107377.",
    "Smith, G. C., &amp; Fortin, A.-S. (2022). Verification of eddy properties in operational oceanographic analysis systems. <i>Ocean Modelling</i>. <i>Details to be checked.</i>",
    "OceanLight: efficient global ocean forecasting via geometry-adaptive unstructured mesh representation (2026). arXiv:2608.16070",
    "Cui, Y., et al. (2025). Forecasting the eddying ocean with a deep neural network (WenHai). <i>Nature Communications</i>, 16. doi:10.1038/s41467-025-57389-2",
    "El Aouni, A., et al. (2025). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>JGR: Machine Learning and Computation</i>. doi:10.1029/2025JH000686",
    "Wang, X., et al. (2024). XiHe: A data-driven model for global ocean eddy-resolving forecasting. arXiv:2402.02995",
    "OceanBench (Mercator Ocean, NeurIPS 2025 Datasets &amp; Benchmarks). github.com/mercator-ocean/oceanbench",
]
for i, r in enumerate(refs, 1):
    s.append(Paragraph(r, small, bulletText=f"{i}."))

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                        title="How strong are the eddies in AI ocean forecasts?", author="")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
