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
    c.drawString(20 * mm, 12 * mm, "Draft research proposal - observation-anchored weighting of multiple AI ocean forecasts")
    c.drawRightString(190 * mm, 12 * mm, f"Page {d.page}")
    c.restoreState()


s = []
s += [P("Do a few real-time ocean observations tell which AI forecast to trust?", h1),
      P("Observation-anchored weighting of multiple AI ocean forecasts. Draft proposal, target AGU (GRL or JGR: Machine Learning and Computation)", sub)]

s.append(P("1. Problem", h2))
s.append(P("Several AI systems now issue global 1-10 day ocean forecasts (WenHai, GLONET, XiHe, WenHai-E2E), alongside "
           "physics-based systems such as GLO12. They differ in architecture and training, so their errors likely differ by "
           "region and regime, but users must still pick one. After the forecasts are issued, a few new in situ observations "
           "arrive, mainly Argo profiles (about one per 300 km x 300 km every 10 days). These observations are too sparse to "
           "rebuild the ocean state, but they may be enough to show which model is right where. Past statistics can "
           "already say which model is usually best in each region; the open question is whether the latest few "
           "observations add anything beyond that."))

s.append(P("2. Scientific question and hypotheses", h2))
s.append(callout([P("After forecasts from several AI ocean models are issued, do a few newly available in situ observations "
                    "(mainly Argo) improve the combined forecast beyond what past skill already tells us, that is, beyond "
                    "the best model chosen per region and a learned weighting that uses no observations?", box),
                   Spacer(1, 4),
                   P("Measured as: RMSE and CRPS of temperature and salinity at withheld Argo floats, at forecast times after "
                     "the weighting is made; 0-300 m is the primary layer, 0-2000 m is reported by layer. Answer is yes if the "
                     "95% bootstrap interval of the error difference against the better of B1r and B4 (Section 4) is above zero.", small)]))
s.append(Spacer(1, 6))
s.append(B("<b>H0 (room to gain).</b> Model errors differ enough that the best model per profile (oracle) beats the "
           "best model per region (B1r) by a margin set in advance."))
s.append(B("<b>H1 (main).</b> Yes. The gain is largest near anchors and shrinks with distance (reported for 0-50, 50-150 and &gt;150 km)."))
s.append(B("<b>H2 (where).</b> The gain is largest where the models disagree most: fronts, eddies and western boundary currents."))
s.append(B("<b>H3 (uncertainty).</b> Used as mixture probabilities, the weights give a lower CRPS than an equal-weight ensemble."))

s.append(P("3. What exists and the gap", h2))
s.append(table([
    ["Line of work", "What it does", "What it leaves open"],
    ["AI ocean forecast models: WenHai, GLONET, XiHe, WenHai-E2E",
     "Each beats GLO12 on global averages", "No study of where each model wins, or how to combine them"],
    ["Learned mixture of AI weather models: MoWE (arXiv 2025)",
     "Gating network blends Pangu, Aurora and FCN3 per grid point; up to 10% lower RMSE than the best model",
     "Weights learned from forecasts only; no observations at run time; atmosphere only"],
    ["Ocean multi-model superensemble: 3DSE (Lenartz et al. 2010)",
     "Uses observations to weight numerical ocean models in 3-D",
     "Regional, numerical models, weights from a past training window"],
    ["Bayesian model averaging (Raftery et al. 2005); superensemble (Krishnamurti et al. 1999)",
     "Skill-based weights and a probabilistic mixture", "Weights static or slowly varying; not spatially resolved from sparse data"],
], [50 * mm, 62 * mm, 58 * mm]))
s.append(Spacer(1, 4))
s.append(P("Gap: no study has used sparse real-time ocean observations to weight multiple AI ocean forecasts in space, "
           "or tested whether observations add skill beyond a learned weighting without them."))

s.append(P("4. Method", h2))
s.append(P("The work has two parts. <b>Part 1 (statistics, no AI):</b> compare every model with real observations to "
           "find which model has been best where, by region, season and depth. This gives the oracle and the regional-best "
           "baseline B1r. <b>Part 2 (AI):</b> at each forecast, use the latest few observations to decide which model will "
           "be right in the coming days, including around the anchors. The study asks whether Part 2 beats Part 1."))
s.append(P("<b>Combined forecast.</b> At location s, depth z and target time: "
           "F(s,z) = Σ<sub>k</sub> W<sub>k</sub>(s,z) F<sub>k</sub>(s,z) + δ(s,z), with W<sub>k</sub> ≥ 0 and Σ W<sub>k</sub> = 1. "
           "The weights come from a small gating network; δ is a bounded bias term, needed because weights alone cannot "
           "fix an error that all models share. For uncertainty, W<sub>k</sub> are used as probabilities of a Gaussian "
           "mixture centred on each F<sub>k</sub>, which makes CRPS well defined."))
s.append(P("<b>Anchors.</b> Argo temperature and salinity profiles are the main anchors because they are the only "
           "global, near-real-time source below the surface, where forecast errors peak (thermocline, ~100 m). Drifter "
           "surface temperature and along-track altimeter SLA are added as secondary anchors. Gap-free satellite SST/SLA "
           "maps are used only as context, not as anchors, because they are dense and already enter most initial conditions."))
s.append(P("<b>Inputs to the gating network.</b> For each anchor: the innovation of every model (observed minus F<sub>k</sub>), "
           "its age, and its distance to s; plus satellite SST/SLA features and the spread between models at s."))
s.append(P("<b>Timeline.</b> Issue time t; update time t<sub>u</sub> = t + Δ (Δ = 1-2 days); target time t + l with l &gt; Δ. "
           "Anchors are Argo profiles within a lookback window (t<sub>u</sub> - w, t<sub>u</sub>], w = 10 days (one Argo "
           "cycle). Only targets after t<sub>u</sub> are scored. Training targets are Argo profiles only, not a gridded "
           "reanalysis, so no test float leaks into training."))
s.append(KeepTogether([table([
    ["", "Method", "Purpose"],
    ["B1", "Best single model over the whole domain (chosen on the training period)", "What a user does today"],
    ["B1r", "Best model per 5° x 5° box and season, as a fixed map (Part 1)", "<b>Key control:</b> what past skill already knows"],
    ["B2", "Equal-weight mean of all models", "Simple ensemble"],
    ["B3", "Static skill weights (regional RMSE over the past 30 days, BMA-like)", "Classical weighting"],
    ["B4", "Same gating network with the observation inputs removed (MoWE-style)", "<b>Key control:</b> isolates what the observations add"],
    ["P", "Proposed observation-anchored weighting", "Main method"],
    ["P-δ", "P without the bias term", "Splits the gain into weighting versus bias correction"],
], [12 * mm, 106 * mm, 52 * mm])]))

s.append(P("5. Data and evaluation", h2))
s.append(B("<b>Experts (frozen, not re-run):</b> archived 1-10 day forecasts from OceanBench: GLONET, XiHe, WenHai, and GLO12. "
           "Keeping GLO12 adds a physics-based model whose errors should differ most from the AI models."))
s.append(B("<b>Observations:</b> Argo T/S 0-2000 m; Global Drifter Program; DUACS along-track SLA; CMEMS gap-free SST and SLA as context."))
s.append(B("<b>Regions:</b> train and test in the Kuroshio Extension and adjacent gyre (about 25-45N, 130-170E). "
           "<b>Transfer test:</b> apply the trained network, unchanged, to the Gulf Stream region to check that it is not tied to one place."))
s.append(B("<b>Test design:</b> whole floats withheld; training and test periods do not overlap; test period opened once."))
s.append(B("<b>Metrics:</b> RMSE and CRPS by distance to nearest anchor, days after update, and depth; block-bootstrap 95% intervals."))
s.append(B("<b>Placebo:</b> anchors from wrong dates. Any remaining gain is not information from the observations."))

s.append(KeepTogether([P("6. Research plan", h2), table([
    ["Step", "Work", "Decision"],
    ["0. Part 1 and oracle gate", "At Argo locations, compute each model's error, the error correlation between models, "
                       "the regional-best map (B1r) and the oracle (best model per profile, chosen with hindsight)",
     "<b>Stop</b> if the oracle beats B1r by less than a threshold set in advance (e.g. 10%): weighting has no room. "
     "The error-diversity result is still reported. Fallback: single-model correction"],
    ["1. Baselines", "B1, B1r, B2, B3", "Numbers fixed before any network is trained"],
    ["2. Main test", "B4 and P with the identical network; only the observation inputs differ", "Answers the question"],
    ["3. Ablations", "P-δ; w = 5, 10, 20 days; Argo only vs all anchors; placebo", "Explains where the gain comes from"],
    ["4. Final test", "One evaluation on the held-out period; Gulf Stream transfer; figures", "Write-up"],
], [26 * mm, 76 * mm, 68 * mm])]))
s.append(Spacer(1, 4))
s.append(P("Planned figures: (1) error correlation between models, oracle versus B1r (H0); (2) RMSE/CRPS of all baselines "
           "and P versus distance to anchor (H1); (3) maps of weights near a Kuroshio eddy; (4) gain versus model "
           "disagreement (H2)."))

s.append(KeepTogether([P("7. Feasibility and risks", h2), table([
    ["Item", "Assessment", "Risk and fallback"],
    ["Forecast data", "OceanBench code and data are public (github mercator-ocean/oceanbench)",
     "3-D forecast download for all four models not yet confirmed; <b>check first</b>. Without at least three experts the idea cannot be tested"],
    ["Model diversity", "All AI models are trained on GLORYS12, so errors may be shared", "Measured by the oracle gate (Step 0) before any modelling"],
    ["Sparsity", "Weights are likely reliable only near anchors", "Results always reported by distance to anchor"],
    ["Coverage", "No Argo on shelves and in shallow or marginal seas (e.g. Gulf of Thailand) or under sea ice",
     "Method does not apply there; it falls back to B1r. Stated as a limitation"],
    ["Compute", "Small gating network on point data; one GPU", "Low"],
], [26 * mm, 72 * mm, 72 * mm])]))

s.append(KeepTogether([P("8. Expected contributions, whatever the result", h2),
    B("<b>Error diversity of AI ocean models.</b> First measurement of whether models trained on the same reanalysis "
      "make different errors. If not, running many models adds little, and training data diversity becomes the priority."),
    B("<b>Value of real-time observations for model choice.</b> Whether the latest observations predict which model "
      "will be right, beyond past regional skill."),
    B("<b>Reach of one Argo profile in an AI forecast system.</b> How far (km) and how long (days) its information "
      "helps, which informs observing system design."),
    B("<b>Calibrated uncertainty for deterministic AI forecasts.</b> The mixture gives a probabilistic forecast "
      "checked against real observations."),
]))

s.append(P("9. Key references", h2))
refs = [
    "Chakraborty, D., Maulik, R., et al. (2025). MoWE: A Mixture of Weather Experts. arXiv:2509.09052",
    "Lenartz, F., et al. (2010). 3-D super-ensemble of ocean models (Ocean Dynamics). <i>Details to be checked.</i>",
    "Krishnamurti, T. N., et al. (1999). Improved weather and seasonal climate forecasts from multimodel superensemble. <i>Science</i>, 285, 1548-1550.",
    "Raftery, A. E., Gneiting, T., Balabdaoui, F., &amp; Polakowski, M. (2005). Using Bayesian model averaging to calibrate forecast ensembles. <i>Mon. Wea. Rev.</i>, 133, 1155-1174.",
    "Hersbach, H. (2000). Decomposition of the continuous ranked probability score for ensemble prediction systems. <i>Wea. Forecasting</i>, 15, 559-570.",
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, 12, eaeh9058.",
    "Cui, Y., et al. (2025). Forecasting the eddying ocean with a deep neural network (WenHai). <i>Nature Communications</i>, 16. doi:10.1038/s41467-025-57389-2",
    "El Aouni, A., et al. (2025). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>JGR: Machine Learning and Computation</i>. doi:10.1029/2025JH000686",
    "Wang, X., et al. (2024). XiHe: A data-driven model for global ocean eddy-resolving forecasting. arXiv:2402.02995",
    "Ryan, A. G., et al. (2015). GODAE OceanView Class 4 forecast verification framework. <i>J. Oper. Oceanogr.</i>, 8(sup1), s98-s111.",
    "OceanBench (Mercator Ocean, NeurIPS 2025 Datasets &amp; Benchmarks). github.com/mercator-ocean/oceanbench",
]
for i, r in enumerate(refs, 1):
    s.append(Paragraph(r, small, bulletText=f"{i}."))

out = sys.argv[1]
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
                        title="Observation-anchored weighting of multiple AI ocean forecasts", author="")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print("ok", out)
