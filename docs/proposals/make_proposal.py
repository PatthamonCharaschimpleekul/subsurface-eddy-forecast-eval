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
    c.drawString(20 * mm, 12 * mm, "Draft research proposal - post-hoc correction of AI ocean forecasts with sparse Argo profiles")
    c.drawRightString(190 * mm, 12 * mm, f"Page {d.page}")
    c.restoreState()


s = []
s += [P("Can satellite SST and SLA carry sparse Argo corrections into AI ocean forecasts?", h1),
      P("Draft proposal, target AGU (GRL or JGR: Machine Learning and Computation)", sub)]

s.append(P("1. Problem", h2))
s.append(P("Several AI systems now issue global 1-10 day ocean forecasts (e.g. WenHai, GLONET, XiHe). After a forecast "
           "is issued, new in situ observations arrive: mainly Argo temperature/salinity profiles, about one profile per "
           "~300 km x 300 km every ~10 days. These observations are too sparse to rebuild the ocean state, and the forecast "
           "has already been issued. The open question is how much of the forecast error these few profiles can still "
           "remove, how far away from each profile, and for how many forecast days. Even the newest end-to-end AI "
           "system (WenHai-E2E) lets Argo correct only large scales (Zhang et al. 2026)."))

s.append(P("2. Scientific question and hypotheses", h2))
s.append(callout([P("After an AI ocean forecast is issued, does spreading newly available Argo profiles along satellite SST "
                    "and SLA patterns reduce the forecast's 0-300 m temperature error at locations more than 100 km from any "
                    "profile, compared with the large-scale optimal-interpolation correction used in current systems "
                    "(e.g. WenHai-E2E)?", box),
                   Spacer(1, 4),
                   P("Measured as: temperature RMSE at withheld Argo floats, at forecast times after the correction is made. "
                     "Answer is yes if the 95% bootstrap interval of the RMSE difference (M2 minus M3, Section 4) is above zero.", small)]))
s.append(Spacer(1, 6))
s.append(B("<b>H1 (main).</b> Yes, and the gain is largest near fronts and eddies, where a static large-scale (~4°) "
           "correction cannot act."))
s.append(B("<b>H2 (lead time).</b> The error reduction decays with forecast lead time; its e-folding time is longer "
           "below the mixed layer than near the surface."))
s.append(B("<b>H3 (many models).</b> One corrector trained on one AI model's forecasts improves the other AI models' "
           "forecasts without retraining, so the method addresses the many-models problem without picking a winner."))

s.append(P("3. What exists and the gap", h2))
s.append(table([
    ["Line of work", "What it does", "What it leaves open"],
    ["AI ocean forecast models: WenHai (Nature Comms 2025), GLONET (JGR:MLC 2025), XiHe",
     "Fast 1-10 day forecasts started from physics-based analyses", "No way to use observations that arrive after the forecast is issued"],
    ["End-to-end AI system: WenHai-E2E (Science Advances 2026)",
     "Builds its own initial state: satellite SST/SSH mapped to 3-D T/S by linear regression, then Argo refines it "
     "by Bayesian OI; beats GLO12v4",
     "Argo corrects only scales above ~4° (4°x4° filter, fixed 30-day window, static covariance); the authors note "
     "spatially varying windows could help. Observations after issue wait for the next cycle"],
    ["AI data assimilation: ADAF-Ocean (arXiv 2025)", "Assimilates sparse data, then re-runs the forecast",
     "Surface variables only; needs model access and a re-run"],
    ["Observation-driven forecast correction: ORCA (arXiv 2025)", "Corrects issued wind forecasts with the latest in situ data",
     "Winds, 48 h; not tested for the ocean interior or multi-day lead times"],
    ["Statistical mapping of Argo: OI (Bretherton et al. 1976; Roemmich & Gilson 2009)",
     "Spreads point information with fixed, isotropic scales", "Ignores fronts and eddies; the baseline to beat"],
], [52 * mm, 58 * mm, 60 * mm]))
s.append(Spacer(1, 4))
s.append(P("Gap: in current AI systems Argo profiles correct only large scales, and only at the next initialisation. "
           "No study has tested whether Argo innovations, spread along satellite surface structure, can correct an "
           "already-issued AI forecast at the mesoscale."))

s.append(P("4. Method (kept minimal)", h2))
s.append(P("<b>Timeline.</b> Three times are kept separate so that the corrected field is always a true forecast, "
           "never an analysis: the <b>issue time</b> t (forecast released); the <b>update time</b> t<sub>u</sub> = t + Δ "
           "(Δ = 1-2 days, when the correction is made); and the <b>target time</b> t + l with l &gt; Δ. Only targets "
           "after t<sub>u</sub> are scored, and no observation after t<sub>u</sub> is used."))
s.append(P("<b>Anchors.</b> Profiles arriving within 1-2 days are too few, so the anchors are all Argo profiles "
           "available at t<sub>u</sub> within a lookback window (t<sub>u</sub> - w, t<sub>u</sub>], with w = 10 days "
           "(one Argo cycle; 5 and 20 days as sensitivity tests). At each anchor the innovation is observed minus "
           "forecast (or initial condition) temperature at the nearest time; its age t<sub>u</sub> minus the profile time "
           "is an input to M2 and M3. Each method turns these point innovations into a correction field that is added "
           "to the forecast:"))
s.append(table([
    ["", "Method", "Role"],
    ["M0", "Raw AI forecast", "Reference"],
    ["M1", "Bias-only correction (mean innovation by region and season)", "Checks that gains are not just bias removal"],
    ["M2", "Optimal interpolation of innovations with static, large-scale covariance, as in the WenHai-E2E "
           "refining step (~4° scales)", "Strongest existing baseline"],
    ["M3", "Flow-guided corrector: small attention / neural-process network whose weights between a grid point and an "
           "anchor depend on distance, time lag and similarity of satellite SST/SLA features", "Proposed method"],
], [10 * mm, 112 * mm, 48 * mm]))
s.append(Spacer(1, 4))
s.append(P("M3 is trained only on Argo profiles as targets (point loss), not on a gridded reanalysis. This avoids the "
           "leakage that occurs when the training target (e.g. GLORYS) has already assimilated the test floats."))

s.append(P("5. Data and evaluation", h2))
s.append(B("<b>Forecasts:</b> archived 1-10 day forecasts from OceanBench (GLONET, XiHe, WenHai, and GLO12 as a "
           "physics reference). The AI forecasts are frozen; no model is trained or re-run."))
s.append(B("<b>Observations:</b> Argo temperature profiles 0-300 m (delayed or real-time QC), plus CMEMS gap-free L4 SST and SLA."))
s.append(B("<b>Region:</b> Kuroshio Extension and the adjacent subtropical gyre (about 25-45N, 130-170E), giving both "
           "energetic fronts and a quiet control area in one domain."))
s.append(B("<b>Test design:</b> whole floats are withheld (never used as anchors); training and test periods do not overlap. "
           "A forecast issued at t never saw profiles after t, so every verification profile is independent of the forecast."))
s.append(B("<b>Metrics:</b> RMSE at withheld floats as a function of (i) distance to nearest anchor (0-50, 50-150, "
           "&gt;150 km), (ii) days after the update time, (iii) depth layer; e-folding time of the gain; block-bootstrap 95% intervals."))
s.append(B("<b>Placebo test:</b> feed anchors from the wrong dates. Any remaining gain means the corrector learned bias, not information from the observations."))

s.append(KeepTogether([P("6. Feasibility", h2), table([
    ["Item", "Assessment", "Risk and fallback"],
    ["Forecast data", "OceanBench code and data are public (GitHub mercator-ocean/oceanbench)",
     "Not yet confirmed that full 3-D forecast fields can be downloaded. <b>First check before any modelling.</b> Fallback: GLONET alone "
     "(daily forecasts on EDITO)"],
    ["Observations", "Argo via argopy; CMEMS SST/SLA with free registration", "Low"],
    ["Data volume", "Estimated about 3,000 Argo profiles per year in the region (to be counted first)", "If too few: enlarge region or add a second year"],
    ["Compute", "OI runs on a CPU; M3 is a small network trained on point data (one GPU, hours)", "Low"],
    ["Result risk", "Gain may be small far from anchors (ORCA gains were largest where data were dense)",
     "A measured 'reach' of Argo for AI forecasts is still a result; target JGR:MLC instead of GRL"],
], [26 * mm, 72 * mm, 72 * mm])]))

s.append(P("Planned figures (GRL limit is about 4): (1) gain versus distance to nearest anchor, M2 vs M3; (2) gain "
           "versus lead day by depth (H2); (3) map example near a Kuroshio eddy; (4) transfer across AI models (H3)."))

s.append(P("7. Key references", h2))
refs = [
    "Bretherton, F. P., Davis, R. E., &amp; Fandry, C. B. (1976). A technique for objective analysis and design of oceanographic experiments. <i>Q. J. R. Meteorol. Soc.</i>, 102, 417-433.",
    "Roemmich, D., &amp; Gilson, J. (2009). The 2004-2008 mean and annual cycle of temperature, salinity, and steric height in the global ocean from the Argo Program. <i>Prog. Oceanogr.</i>, 82, 81-100.",
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, 12, eaeh9058.",
    "Cui, Y., et al. (2025). Forecasting the eddying ocean with a deep neural network (WenHai). <i>Nature Communications</i>, 16. doi:10.1038/s41467-025-57389-2",
    "El Aouni, A., et al. (2025). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>JGR: Machine Learning and Computation</i>. doi:10.1029/2025JH000686",
    "Wang, X., et al. (2024). XiHe: A data-driven model for global ocean eddy-resolving forecasting. arXiv:2402.02995",
    "Xiang, Y., et al. (2025). Advancing ocean state estimation with efficient and scalable AI (ADAF-Ocean). arXiv:2511.06041",
    "Peduto, M., Yang, Q., Giezendanner, J., Tuia, D., &amp; Wang, S. (2025). Observation-driven correction of numerical weather prediction for marine winds (ORCA). arXiv:2512.03606",
    "Ryan, A. G., et al. (2015). GODAE OceanView Class 4 forecast verification framework: global ocean inter-comparison. <i>J. Oper. Oceanogr.</i>, 8(sup1), s98-s111.",
    "OceanBench: benchmark for short-range AI ocean forecasts (Mercator Ocean, NeurIPS 2025 Datasets &amp; Benchmarks). github.com/mercator-ocean/oceanbench",
]
for i, r in enumerate(refs, 1):
    s.append(Paragraph(r, small, bulletText=f"{i}."))
s.append(Spacer(1, 4))
s.append(P("<i>Note: author lists and volume details for WenHai and XiHe should be checked against the published versions before submission.</i>", small))

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                        title="Post-hoc correction of AI ocean forecasts with sparse Argo profiles", author="")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
