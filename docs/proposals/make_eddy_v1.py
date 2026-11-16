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
s += [P("Which ocean forecast system gets the eddy right? Evaluating AI and physics-based forecasts of mesoscale eddies with sparse observations", h1),
      P("Draft proposal, target AGU (GRL, JGR: Oceans, or JGR: Machine Learning and Computation)", sub)]

s.append(P("1. Problem", h2))
s.append(P("Mesoscale eddies hold most of the ocean's kinetic energy and carry heat, salt and nutrients; their forecasts "
           "matter for navigation, fisheries, acoustics and search and rescue. Several AI systems now claim better eddy "
           "forecasts than numerical systems: WenHai-E2E reports a 10-day eddy hit rate of 69% against 41% for GLO12v4 "
           "(Zhang et al. 2026). But each study compares its own model with one numerical system, mostly from surface sea "
           "level only, under its own setup. It is not known how the systems compare on the same eddies, whether they get "
           "the eddy's subsurface structure right, or whether the few observations that arrive after a forecast can show "
           "which system's forecast of a given eddy to trust."))

s.append(P("2. Scientific questions and hypotheses", h2))
s.append(callout([
    P("Q1 (main). For the same mesoscale eddies, how do AI and physics-based forecast systems differ in forecasting eddy "
      "occurrence, position, amplitude and subsurface structure over 1-10 days?", box),
    Spacer(1, 6),
    P("Q2 (follow-on). Can sparse observations of an eddy that arrive after the forecast (along-track sea level, Argo, "
      "drifters) identify which system's forecast of that eddy will be most accurate in the following days?", box)]))
s.append(Spacer(1, 6))
s.append(B("<b>H1.</b> AI systems place eddies better but underestimate their amplitude and subsurface anomaly, because "
           "they smooth small scales."))
s.append(B("<b>H2.</b> Errors differ from eddy to eddy between systems: no system is best for most eddies."))
s.append(B("<b>H3.</b> For a given eddy, the system that best matches the latest observations stays best for the next "
           "3-5 days more often than the system that is best on average."))

s.append(P("3. What exists and the gap", h2))
s.append(table([
    ["Work", "What it does", "What it leaves open"],
    ["WenHai-E2E (Science Advances 2026)", "Eddy hit/miss/false-alarm rates and position, radius, amplitude errors, "
     "WenHai-E2E vs GLO12v4", "Two systems only; surface (SLA) eddies only"],
    ["AI forecast models: WenHai, XiHe, GLONET", "Claim eddy-resolving skill, mostly from gridded RMSE",
     "No like-for-like eddy comparison across systems"],
    ["OceanBench (Mercator, NeurIPS 2025)", "Common benchmark for GLONET, XiHe, WenHai, GLO12",
     "Grid and point metrics; eddy-by-eddy evaluation to be checked"],
    ["Eddy detection and tracking (Chelton et al. 2011; META3.2 atlas)", "Detects and tracks eddies in satellite sea level",
     "Used for observed eddies, rarely to verify forecasts"],
    ["Argo eddy composites (Chaigneau et al. 2011; Zhang et al. 2014)", "Subsurface structure of eddies from Argo",
     "Not used to verify forecast eddies"],
], [52 * mm, 62 * mm, 56 * mm]))
s.append(Spacer(1, 4))
s.append(P("Gap: no study compares several AI and physics-based systems on the same eddies, including below the "
           "surface, or tests whether sparse observations can tell which system to trust for each eddy."))

s.append(P("4. Method", h2))
s.append(P("<b>No model is run.</b> Only forecasts already published by their producers are used."))
s.append(table([
    ["Item", "Choice"],
    ["Forecast systems", "At least three of: GLO12 (CMEMS), RTOFS (NOAA), GLONET (Mercator), and XiHe and WenHai if "
     "OceanBench provides their forecasts"],
    ["Observed eddies (truth)", "Eddies detected and tracked in gridded satellite sea level (DUACS) with an open "
     "algorithm (py-eddy-tracker); the same algorithm is applied to each forecast's sea surface height"],
    ["Independent checks", "Along-track altimeter sea level (not smoothed by gridding); Argo profiles inside eddies for "
     "subsurface structure"],
    ["Region and period", "Kuroshio Extension (about 25-45N, 130-170E), one eddy-rich region; one year in which all "
     "systems are available"],
    ["Lead times", "1-10 days"],
], [40 * mm, 130 * mm]))
s.append(Spacer(1, 6))
s.append(P("<b>Part 1 (Q1, H1, H2).</b> Match each forecast eddy to an observed eddy. For each system and lead day: "
           "hit, miss and false-alarm rates; errors of centre position, radius and amplitude; and, where an Argo "
           "profile falls inside an observed eddy, the error of the temperature and salinity anomaly profile. "
           "Then compare systems eddy by eddy: how often each system is best, and how correlated their errors are."))
s.append(P("<b>Part 2 (Q2, H3).</b> Keep three times separate: issue time t, update time t + Δ (Δ = 1-2 days) and "
           "target time after the update. For each eddy at the update time, measure each system's misfit to the latest "
           "sparse observations of that eddy (along-track passes, Argo, drifters). A simple rule picks the system with "
           "the smallest recent misfit; it is scored on later days against (a) always using the system that is best on "
           "average and (b) the equal-weight mean. No neural network is needed at this stage."))

s.append(KeepTogether([P("5. Feasibility and risks", h2), table([
    ["Item", "Assessment", "Risk and fallback"],
    ["Forecast archives", "GLO12 (CMEMS), RTOFS (AWS Open Data), GLONET (EDITO), OceanBench",
     "Not yet confirmed that past forecasts for every issue date are kept. <b>Check first.</b> Fallback: the systems "
     "that are archived, at least three"],
    ["Compute", "Regional subsets; eddy detection runs on a laptop", "Low"],
    ["Truth quality", "Gridded sea level smooths small eddies", "Use eddies larger than ~50 km and 5 cm, as in "
     "WenHai-E2E; check with along-track data"],
    ["Subsurface sample", "Few Argo profiles fall inside eddies on a given day", "Pool over the year and composite by "
     "eddy type (cyclonic, anticyclonic)"],
    ["Part 2 result", "Selection may not beat the best system", "Part 1 stands alone as a paper"],
], [30 * mm, 66 * mm, 74 * mm])]))

s.append(KeepTogether([P("6. Expected contributions", h2),
    B("First like-for-like comparison of AI and physics-based eddy forecasts on the same eddies."),
    B("First check of forecast eddies below the surface against Argo, where AI smoothing should show most."),
    B("A test of whether sparse observations arriving after a forecast can say which system to trust for each eddy."),
    Spacer(1, 4),
    P("Planned figures: (1) hit rate and position/amplitude error versus lead day for each system; (2) subsurface "
      "anomaly profiles of forecast versus Argo composites; (3) how often each system is best, eddy by eddy, with error "
      "correlations (H2); (4) skill of observation-based selection versus best-on-average (H3).")]))

s.append(P("7. Key references", h2))
refs = [
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, 12, eaeh9058.",
    "Chelton, D. B., Schlax, M. G., &amp; Samelson, R. M. (2011). Global observations of nonlinear mesoscale eddies. <i>Prog. Oceanogr.</i>, 91, 167-216.",
    "Pegliasco, C., et al. (2022). META3.1exp: a new global mesoscale eddy trajectory atlas derived from altimetry. <i>Earth Syst. Sci. Data</i>, 14, 1087-1107. <i>Version to be checked.</i>",
    "Chaigneau, A., et al. (2011). Vertical structure of mesoscale eddies in the eastern South Pacific Ocean: a composite analysis from altimetry and Argo profiling floats. <i>J. Geophys. Res.</i>, 116, C11025.",
    "Zhang, Z., Wang, W., &amp; Qiu, B. (2014). Oceanic mass transport by mesoscale eddies. <i>Science</i>, 345, 322-324.",
    "Cui, Y., et al. (2025). Forecasting the eddying ocean with a deep neural network (WenHai). <i>Nature Communications</i>, 16. doi:10.1038/s41467-025-57389-2",
    "El Aouni, A., et al. (2025). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>JGR: Machine Learning and Computation</i>. doi:10.1029/2025JH000686",
    "Wang, X., et al. (2024). XiHe: A data-driven model for global ocean eddy-resolving forecasting. arXiv:2402.02995",
    "Crocker, R., et al. (2020). An approach to the verification of high-resolution ocean models using spatial methods. <i>Ocean Science</i>, 16, 831-845.",
    "OceanBench (Mercator Ocean, NeurIPS 2025 Datasets &amp; Benchmarks). github.com/mercator-ocean/oceanbench",
]
for i, r in enumerate(refs, 1):
    s.append(Paragraph(r, small, bulletText=f"{i}."))

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                        title="Eddy forecasts from AI and physics-based systems", author="")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
