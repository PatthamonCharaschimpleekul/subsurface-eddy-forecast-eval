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
    c.drawString(20 * mm, 12 * mm, "Research plan - subsurface structure of forecast eddies")
    c.drawRightString(190 * mm, 12 * mm, f"Page {d.page}")
    c.restoreState()


s = []
s += [P("Research plan: subsurface structure of forecast eddies", h1),
      P("Data sources (checked 16 Nov 2026) and work steps. Question: how well do AI and physics-based ocean forecasts "
        "reproduce the observed subsurface structure of mesoscale eddies over 1-10 day lead times?", sub)]

s.append(P("1. Forecast data: found, open, no login", h2))
s.append(P("OceanBench (Mercator Ocean) hosts archived forecasts of seven systems on a public S3 store "
           "(s3.waw3-1.cloudferro.com/oceanbench-bucket/public/...). The core systems have <b>weekly runs from 4 Jan 2023 to 31 Dec 2025</b> "
           "(157 runs each), started from GLO12 nowcasts and forced by IFS forecasts, so they are true "
           "forecasts. Files are chunked zarr: only the Kuroshio box needs to be downloaded. Access was tested at six "
           "dates spread over 2023-2025 for each system; every run is checked in step 2."))
s.append(table([
    ["System", "Type", "Grid", "Depth levels (max)", "Lead days", "Years found"],
    ["GLO12", "Physics (NEMO + DA)", "1/12°", "50 (5,700 m)", "10", "2023-2025"],
    ["GLO36V1", "Physics", "1/12° grid", "50 (5,700 m)", "7", "2023 to early 2024 only"],
    ["WenHai", "AI", "1/12°", "23 (644 m)", "10", "2023-2025"],
    ["XiHe", "AI", "1/12°", "23 (644 m)", "10", "2023-2025"],
    ["GLONET", "AI", "1/4°", "21 (5,275 m)", "10", "2023-2025"],
    ["LangYa", "AI", "1/12°", "32 (541 m)", "7", "2024 only"],
    ["Persistence", "Baseline", "1/12°", "as GLO12", "10", "to check"],
], [24 * mm, 32 * mm, 22 * mm, 34 * mm, 18 * mm, 40 * mm]))
s.append(Spacer(1, 4))
s.append(P("Not used: RTOFS (2024 archive starts 27 Jan, and global 3-D fields are only in HYCOM binary files); "
           "HClimRep (only 9 depth levels). Main comparison: GLO12 against WenHai, XiHe and GLONET over 2023-2025; GLO36V1 and LangYa are added only for the periods they cover. Common depth range for all systems: 0-541 m, so the study uses 0-500 m.", small))

s.append(P("2. Observation data", h2))
s.append(table([
    ["Data", "Source", "Access", "Role"],
    ["Argo T/S profiles 2023-2025", "Ifremer ERDDAP (ArgoFloats), adjusted values and QC flags available",
     "Open; pilot already downloaded", "Subsurface truth"],
    ["Daily gridded sea level", "CMEMS DUACS (best), or NOAA blended SLA (used in pilot)",
     "DUACS: free Copernicus Marine account (you register); NOAA: open", "Find eddies"],
    ["Eddy atlas (optional)", "META3 (AVISO)", "Free AVISO account (you register)", "Cross-check own detection"],
    ["Climatology", "WOA23, 0.25°, monthly (NOAA NCEI)", "Open", "Anomaly baseline"],
    ["Along-track sea level", "CMEMS L3", "Copernicus Marine account", "Optional surface check"],
], [34 * mm, 62 * mm, 44 * mm, 30 * mm]))

s.extend([P("3. Sample size, 2023-2025 (counted)", h2),
    P("Runs start every 7 days and cover lead days 0-9, so each Argo profile is matched by one or two runs at "
      "particular lead days, not by all ten. Lead day 0 (the initial state, which already contains Argo) is excluded. "
      "Counts below use the real run dates and the pilot eddy detection:"),
    table([
    ["", "Anticyclonic", "Cyclonic", "Total"],
    ["Argo profiles in the region (all, 3 years)", "", "", "18,482"],
    ["Profiles inside eddies (radius ≥ 50 km, amplitude ≥ 5 cm), 246 floats", "2,505", "3,159", "5,664"],
    ["Forecast-profile pairs, lead days 1-9", "3,195", "3,984", "7,179"],
    ["Pairs per lead day (range over days 1-9)", "332-399", "396-509", "746-895"],
    ["Pairs per lead group (days 1-3 / 4-6 / 7-9)", "1,029-1,113", "1,277-1,359", "2,306-2,472"],
], [86 * mm, 28 * mm, 28 * mm, 28 * mm]),
    Spacer(1, 4),
    P("About 93% of pairs reach 500 m. This is enough to report by lead day and eddy type without adding a second "
      "region; the Gulf Stream stays as an option for a robustness check.", small)])

s.append(KeepTogether([P("4. Work steps", h2), table([
    ["Step", "What", "Output", "Check before moving on"],
    ["1. Environment", "Python with xarray, zarr, fsspec, argopy, py-eddy-tracker", "Working setup",
     "Open one OceanBench forecast and read one Kuroshio subset"],
    ["2. Forecast subsets", "Download 25-45N, 130-170E, 0-550 m, T, S, SSH for each system, 157 runs (2023-2025)",
     "Local regional files", "Size per system logged; spot-check maps against the published OceanBench plots"],
    ["3. Observed eddies", "Run py-eddy-tracker on daily DUACS (or NOAA) sea level for 2023-2025",
     "Daily eddy contours, centres, radius, amplitude", "Compare counts with the pilot and with META3"],
    ["4. Argo matching", "QC-filtered Argo profiles; flag those inside eddies; distance to centre / radius",
     "Table of in-eddy profiles", "Counts close to the pilot (about 5,700 over 3 years)"],
    ["5. Anomalies", "Observed and forecast T/S minus WOA23 climatology on common depths 0-500 m",
     "Anomaly profiles", "Outside-eddy anomalies near zero on average"],
    ["6. Forecast at profiles", "Interpolate each system's forecast to each profile (place, time, depth), lead days 1-9",
     "Matched forecast-observation pairs", "Reproduce OceanBench Class-4 RMSE for one system"],
    ["7. Measures", "Strength ratio at core depth, core-depth error, anomaly-profile RMSE; surface position error",
     "Scores by system, eddy type, lead group, depth", "Persistence baseline behaves as expected"],
    ["8. Statistics", "Block bootstrap by float, 95% intervals, two-sided comparisons", "Significance of differences",
     "Results stable when one month is left out"],
    ["9. Figures and paper", "Composite profiles; strength ratio and core-depth error versus lead; surface vs subsurface "
     "error; example eddy", "Draft for GRL or JGR: Oceans", "Advisor review"],
], [24 * mm, 62 * mm, 40 * mm, 44 * mm])]))

s.append(KeepTogether([P("5. Decision points", h2),
    B("<b>After step 2:</b> if any AI system's files fail or look wrong, drop it; minimum is one AI and one physics system."),
    B("<b>After step 4:</b> if in-eddy profiles are far below the pilot count, add the Gulf Stream region."),
    B("<b>After step 7:</b> if no system differs from another, the result is still reported: it shows that surface eddy "
      "scores carry over to the interior."),
]))

s.append(KeepTogether([P("6. What you need to do yourself", h2),
    B("Register free accounts for Copernicus Marine (DUACS sea level) and, optionally, AVISO (META3 atlas). "
      "Credentials stay with you; they are not needed for the forecasts or Argo."),
    B("Disk space for the regional forecast subsets: not yet measured; roughly three times the one-year size. "
      "Step 2 measures one run first and gives the total before the full download."),
    B("Confirm the region and year with the advisor (Kuroshio Extension, 2023-2025)."),
]))

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                        title="Research plan - subsurface structure of forecast eddies", author="")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
