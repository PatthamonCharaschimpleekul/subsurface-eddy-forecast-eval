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
    c.drawString(20 * mm, 12 * mm, "Draft research proposal - subsurface structure of forecast eddies")
    c.drawRightString(190 * mm, 12 * mm, f"Page {d.page}")
    c.restoreState()


s = []
s += [P("Below the surface: how well do AI and physics-based ocean forecasts reproduce the structure of mesoscale eddies?", h1),
      P("Draft proposal for discussion, target AGU (GRL or JGR: Oceans)", sub)]

s.append(P("1. Problem", h2))
s.append(P("Mesoscale eddies carry most of their heat and salt anomaly below the surface, around the thermocline, where "
           "it matters for underwater acoustics, typhoon intensity, fisheries and subsurface marine heatwaves. AI ocean "
           "forecast systems now report better eddy scores than numerical systems (e.g. a 10-day eddy hit rate of 69% "
           "against 41% for GLO12v4; Zhang et al. 2026), but every eddy evaluation of a forecast so far, for AI or "
           "numerical systems, uses surface sea level only. A forecast can place an eddy correctly at the surface and "
           "still get the temperature and salinity structure beneath it wrong; current metrics would not show this. "
           "Forecast errors in temperature also peak near the thermocline (~100 m; Zhang et al. 2026)."))

s.append(P("2. Scientific question", h2))
s.append(callout([
    P("How well do AI and physics-based ocean forecasts reproduce the observed subsurface structure of mesoscale "
      "eddies over 1-10 day lead times?", box),
    Spacer(1, 6),
    P("<b>What we measure.</b> For each Argo profile that falls inside a satellite-detected eddy, the forecast and "
      "observed temperature and salinity anomaly profiles (0-500 m) at the same place and time. From these: "
      "(1) <b>strength ratio</b> at the eddy core depth (forecast / observed anomaly; 1 = correct), (2) error in the "
      "<b>depth</b> of the maximum anomaly, and (3) anomaly-profile RMSE. The eddy's surface position error is "
      "measured for the same cases, so errors from a misplaced eddy and from a wrong vertical structure are kept apart.", small),
    Spacer(1, 3),
    P("<b>How we decide.</b> Two systems differ if the 95% block-bootstrap interval (blocks by float) of the difference "
      "excludes zero; the sign gives the direction. Results are reported by eddy type (cyclonic, anticyclonic), "
      "lead day and depth.", small)]))
s.append(Spacer(1, 6))
s.append(P("<b>Competing expectations.</b> (a) AI forecasts give eddy anomalies that are weaker or shallower than "
           "observed and than physics-based forecasts, because they infer the interior largely from surface fields "
           "and their squared-error training losses favour smooth fields. (b) There is no systematic difference, "
           "because AI systems are trained on eddy-resolving reanalyses that already contain realistic eddy structure. "
           "As a by-product, comparing surface and subsurface errors for the same eddies shows whether surface eddy "
           "scores are a reliable guide to subsurface skill."))

s.append(P("3. What exists and the gap", h2))
s.append(table([
    ["Work", "What it shows", "What it leaves open"],
    ["Smoothing in AI ocean models: WenHai (Nature Comms 2025), LanTu (arXiv 2025)",
     "Eddy kinetic energy suppressed in some AI forecasts (e.g. XiHe), compared with reanalysis",
     "Field averages against reanalysis; no eddy-by-eddy or observation-based check"],
    ["Surface eddy verification: WenHai-E2E (2026), OceanLight (arXiv 2026), LICOM (EGU 2026), Smith &amp; Fortin (2022)",
     "Eddy detection rates; position, radius and amplitude errors from sea level (LICOM: amplitude 22% too low)",
     "Surface only"],
    ["Class-4 verification (Ryan et al. 2015)", "Forecast T/S against Argo profiles, globally",
     "Not separated by whether the profile is inside an eddy"],
    ["Argo eddy composites (Chaigneau et al. 2011; Zhang et al. 2013)", "Observed subsurface structure of eddies",
     "Not used to verify forecasts"],
], [55 * mm, 62 * mm, 53 * mm]))
s.append(Spacer(1, 4))
s.append(P("Gap: a literature check (November 2026) found no study that verifies the subsurface structure of forecast "
           "eddies against observations, for either AI or physics-based systems."))

s.append(KeepTogether([P("4. Method", h2),
    P("<b>No model is run.</b> Only forecasts already published by their producers are used."),
    table([
    ["Item", "Choice"],
    ["Forecast systems", "OceanBench archive, weekly runs 2023-2025: AI systems WenHai, XiHe and GLONET; physics-based GLO12 "
     "(GLO36V1 and LangYa for the periods they cover). All cover 0-500 m; no login needed"],
    ["Observed eddies", "Detected in daily satellite sea level with py-eddy-tracker (or the META3 atlas)"],
    ["Subsurface truth", "Argo profiles inside observed eddies, anomalies against a common climatology (WOA). Profiles "
     "measured after the forecast issue time are independent of the forecast"],
    ["Region and period", "Kuroshio Extension (25-45N, 130-170E), 2023-2025"],
], [40 * mm, 130 * mm])]))
s.append(Spacer(1, 6))
s.append(P("<b>Steps.</b> (1) Detect eddies daily and flag Argo profiles inside them. (2) For each flagged profile, take "
           "every forecast valid at that time (issued 1-10 days earlier) and interpolate it to the profile. (3) Compute "
           "the three measures and the eddy's surface position error. (4) Build composites by eddy type and compare "
           "systems by lead day and depth."))

s.append(KeepTogether([P("5. Pilot: is there enough Argo data?", h2),
    P("Counted for 2023-2025 in the study region, with a simplified closed-contour eddy detection on NOAA daily blended "
      "sea level, and matched to the actual weekly forecast run dates:"),
    table([
    ["", "Count"],
    ["Argo profiles in the region", "18,482"],
    ["Inside anticyclonic eddies (radius ≥ 50 km, amplitude ≥ 5 cm)", "2,505"],
    ["Inside cyclonic eddies (same thresholds)", "3,159"],
    ["Forecast-profile pairs, lead days 1-9", "7,179 (746-895 per lead day)"],
], [110 * mm, 60 * mm]),
    Spacer(1, 4),
    P("Eddies covered 30-32% of the ocean area; every month had at least 84 in-eddy profiles. Because runs are weekly, "
      "each profile is matched at one or two lead days. Profiles from a float trapped in one eddy are not independent, "
      "so intervals are bootstrapped by float (246 floats contribute). The counts are "
      "to be confirmed with py-eddy-tracker and quality-controlled Argo data.", small)]))

s.append(KeepTogether([P("6. Feasibility and risks", h2), table([
    ["Item", "Assessment", "Risk and fallback"],
    ["Forecast archives", "OceanBench public archive; access tested at sample dates for all systems",
     "Every run to be checked on download; drop a system if its files fail"],
    ["Argo sample", "About 5,700 in-eddy profiles and 7,200 forecast pairs over 3 years (pilot)", "Low; Gulf Stream as an option"],
    ["Eddies without a surface signal", "Missed, because eddies are found from sea level", "Stated as a limitation"],
    ["Compute", "Interpolation at profile points only; a laptop is enough", "Low"],
], [32 * mm, 66 * mm, 72 * mm])]))

s.append(KeepTogether([P("7. Expected contribution", h2),
    P("The first observation-based check of forecast eddies below the surface, for AI and physics-based systems on the "
      "same eddies. It shows whether the eddy skill now reported from sea level carries over to the interior, where "
      "most applications need it, and gives a test that new AI systems can be checked against."),
    Spacer(1, 4),
    P("Planned figures: (1) composite anomaly profiles, forecast versus Argo, by eddy type and system; (2) strength "
      "ratio and core-depth error versus lead day; (3) surface versus subsurface error for the same eddies; "
      "(4) an example eddy cross-section in the Kuroshio Extension.")]))

s.append(P("8. Key references", h2))
refs = [
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, 12, eaeh9058.",
    "Cui, Y., et al. (2025). Forecasting the eddying ocean with a deep neural network (WenHai). <i>Nature Communications</i>, 16. doi:10.1038/s41467-025-57389-2",
    "LanTu: dynamics-enhanced deep learning for eddy-resolving ocean forecasting (2025). arXiv:2505.10191",
    "OceanLight: efficient global ocean forecasting via geometry-adaptive unstructured mesh representation (2026). arXiv:2608.16070",
    "Forecasting ocean mesoscale eddies in the Northwest Pacific with the LICOM Forecast System (2026). EGU26-7397.",
    "Smith, G. C., &amp; Fortin, A.-S. (2022). Verification of eddy properties in operational oceanographic analysis systems. <i>Ocean Modelling</i>. <i>Details to be checked.</i>",
    "Ryan, A. G., et al. (2015). GODAE OceanView Class 4 forecast verification framework. <i>J. Oper. Oceanogr.</i>, 8(sup1), s98-s111.",
    "Chaigneau, A., et al. (2011). Vertical structure of mesoscale eddies in the eastern South Pacific Ocean: a composite analysis from altimetry and Argo profiling floats. <i>J. Geophys. Res.</i>, 116, C11025.",
    "Zhang, Z., Zhang, Y., Wang, W., &amp; Huang, R. X. (2013). Universal structure of mesoscale eddies in the ocean. <i>Geophys. Res. Lett.</i>, 40, 3677-3681.",
    "Chelton, D. B., Schlax, M. G., &amp; Samelson, R. M. (2011). Global observations of nonlinear mesoscale eddies. <i>Prog. Oceanogr.</i>, 91, 167-216.",
    "El Aouni, A., et al. (2025). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>JGR: Machine Learning and Computation</i>. doi:10.1029/2025JH000686",
    "OceanBench (Mercator Ocean, NeurIPS 2025 Datasets &amp; Benchmarks). github.com/mercator-ocean/oceanbench",
]
for i, r in enumerate(refs, 1):
    s.append(Paragraph(r, small, bulletText=f"{i}."))

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                        title="Subsurface structure of forecast eddies", author="")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
