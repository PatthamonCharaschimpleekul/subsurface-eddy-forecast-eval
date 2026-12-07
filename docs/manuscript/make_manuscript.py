"""Build docs/manuscript/Manuscript_Subsurface_Eddies_2024.pdf (AGU-style draft, 2024 temperature results).
Run with a Python that has reportlab (the system Python here):  python docs/manuscript/make_manuscript.py
Numbers come from docs/full2024/ (s7_eval, s7e, s7f, s7g, s7i outputs of 2026-11-18)."""
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE = os.path.dirname(os.path.abspath(__file__))
F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("TNR", F + "times.ttf"))
pdfmetrics.registerFont(TTFont("TNRB", F + "timesbd.ttf"))
pdfmetrics.registerFont(TTFont("TNRI", F + "timesi.ttf"))
pdfmetrics.registerFont(TTFont("TNRBI", F + "timesbi.ttf"))
pdfmetrics.registerFontFamily("TNR", normal="TNR", bold="TNRB", italic="TNRI", boldItalic="TNRBI")

body = ParagraphStyle("b", fontName="TNR", fontSize=11, leading=16.5, alignment=TA_JUSTIFY, spaceAfter=7)
title = ParagraphStyle("t", fontName="TNRB", fontSize=15, leading=20, alignment=TA_CENTER, spaceAfter=10)
cen = ParagraphStyle("c", parent=body, alignment=TA_CENTER, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName="TNRB", fontSize=12, leading=16, spaceBefore=10, spaceAfter=5)
h2 = ParagraphStyle("h2", fontName="TNRBI", fontSize=11, leading=15, spaceBefore=6, spaceAfter=3)
bullet = ParagraphStyle("bl", parent=body, leftIndent=14, bulletIndent=3, spaceAfter=3)
cap = ParagraphStyle("cap", parent=body, fontSize=9.5, leading=12.5, spaceAfter=10)
cell = ParagraphStyle("cell", fontName="TNR", fontSize=9, leading=11)
cellb = ParagraphStyle("cellb", parent=cell, fontName="TNRB")
ref = ParagraphStyle("ref", parent=body, fontSize=10, leading=13.5, leftIndent=14, firstLineIndent=-14, spaceAfter=3,
                     alignment=0)
note = ParagraphStyle("note", parent=body, fontName="TNRI", fontSize=9.5, leading=12.5, alignment=TA_CENTER)

P = lambda t, s=body: Paragraph(t, s)
B = lambda t: Paragraph(t, bullet, bulletText="•")


def table(rows, widths, bold_first=True):
    data = [[Paragraph(c, cellb if (bold_first and i == 0) else cell) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1, splitByRow=0)  # keep tables whole
    t.setStyle(TableStyle([("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black), ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.black),
                           ("LINEBELOW", (0, -1), (-1, -1), 0.8, colors.black), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
                           ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return t


def fig(name, width_mm, caption):
    from reportlab.lib.utils import ImageReader
    path = os.path.join(HERE, name); w, h = ImageReader(path).getSize()
    return KeepTogether([Image(path, width=width_mm * mm, height=width_mm * mm * h / w), Spacer(1, 4), P(caption, cap)])


def footer(c, d):
    c.saveState(); c.setFont("TNR", 8.5); c.setFillGray(0.35)
    c.drawString(20 * mm, 10 * mm, "Draft manuscript, 2024 only. Not for distribution.")
    c.drawRightString(190 * mm, 10 * mm, f"{d.page}")
    c.restoreState()


s = []
s += [P("Subsurface Structure of Mesoscale Eddies in Artificial Intelligence and Physics-Based Ocean Forecasts: "
        "An Argo Composite Evaluation in the Kuroshio Extension", title),
      P("Patthamon Charaschimpleekul and Lv Lu", cen), P("<i>College of Intelligent Systems Science and Engineering, Harbin Engineering University, Harbin, China</i>", cen),
      P("Corresponding author: Lv Lu (lulv@hrbeu.edu.cn)", cen), Spacer(1, 4),
      P("Manuscript prepared for JGR: Oceans (Research Article). Draft; one year (2024).", note), Spacer(1, 6)]

s += [P("Key Points", h1),
      B("Forecasts keep 85-92% of the observed subsurface eddy temperature anomaly, but two data-driven systems weaken cold eddies"),
      B("In two data-driven forecasts, sea level drifts out of balance with ocean density within a week, in two ocean basins"),
      B("Surface eddy scores favor data-driven forecasts more than subsurface scores do, and rankings differ between warm and cold eddies")]

s += [P("Abstract", h1), P(
    "Artificial intelligence (AI) ocean forecast systems now score better than numerical systems on sea-level eddy metrics, but forecast eddies "
    "have been verified only at the surface. We evaluate the subsurface temperature, salinity and potential density of "
    "mesoscale eddies in one physics-based system (GLO12) and four AI systems (WenHai, XiHe, GLONET, LangYa) over 1-9 "
    "day leads, using 52 weekly runs from 2024 in the Kuroshio Extension and 1,841 Argo profiles inside "
    "satellite-detected eddies as composite truth. Forecasts keep 85-92% of the observed 100-400 m anomaly, except "
    "XiHe and GLONET cyclones (74-81%), and none makes eddies shallower. XiHe and GLONET also carry 0.06-0.08 °C of "
    "subsurface error that their surface error does not explain. A steric test on the forecasts' own fields shows "
    "why: by day 7, 20-25% of their eddy-scale sea level is not explained by their own temperature and salinity, "
    "against 13% in GLO12, WenHai and LangYa; the drift recurs in the Gulf Stream and is not a grid-resolution effect. "
    "A lower profile root-mean-square error (RMSE) does not mean a better interior: XiHe has among the lowest RMSE at 7-9 days but the weakest "
    "cyclones. Ranked on identical profiles, surface and subsurface scores agree only when eddy types are pooled, and "
    "three of four AI systems rank above GLO12 at the surface but only WenHai does below it. Surface eddy scores are "
    "therefore not a reliable guide to the subsurface skill of AI ocean forecasts.")]

s += [P("Plain Language Summary", h1), P(
    "Ocean eddies are swirling water masses about 100 km across that carry heat far below the sea surface. New "
    "computer forecasts based on artificial intelligence (AI) predict them well at the surface, but nobody had checked "
    "whether they get the water below right. We used thousands of temperature measurements from Argo robotic floats "
    "that happened to sample eddies in the northwest Pacific in 2024, averaged them into a typical warm eddy and a "
    "typical cold eddy, and compared them with what five forecast systems predicted at the same places and times. "
    "Most forecasts keep almost all of the eddy signal for nine days. One AI system (XiHe) makes cold eddies too weak, "
    "and one (WenHai) keeps warm eddies better than simply assuming nothing changes. How well a forecast does at the "
    "surface, or on a standard error score, does not tell whether it gets the eddy right underneath. In two of the AI "
    "systems, the sea surface also drifts away from what the water below implies, which explains why their surface "
    "skill says little about the eddy interior.")]

s += [P("1 Introduction", h1), P(
    "Mesoscale eddies dominate ocean variability at scales of 50-200 km and carry most of their heat and salt anomaly "
    "around the thermocline, well below the surface (Chelton et al., 2011; Chaigneau et al., 2011; Zhang et al., 2013). "
    "This subsurface structure sets the thermocline depth and sound-speed structure that underwater acoustics depend on, "
    "controls how much heat eddies store and carry, and hosts subsurface marine heatwaves. (The mixed layer above about "
    "100 m is shown in the full-column composites but is not the focus of the measures, which use 100-400 m.) Short-range ocean forecasts are now produced both by data-assimilating numerical "
    "systems and by artificial intelligence (AI) systems trained on reanalyses (Wang et al., 2024; Cui et al., 2025; El Aouni et al., 2025b; "
    "Zhang et al., 2026). Recent AI systems report higher eddy detection rates than numerical systems in forecast sea "
    "level (Zhang et al., 2026), and AI forecasts are known to be smoother than reanalysis, with reduced eddy kinetic "
    "energy in some systems (Cui et al., 2025)."),
    P("Eddy verification of forecasts has so far used sea level only: detection rates and position, radius and "
      "amplitude errors of eddies found in forecast and observed sea surface height (SSH). Profile-based (Class-4) "
      "verification compares forecast temperature and salinity with Argo globally, but does not separate profiles "
      "inside eddies (Ryan et al., 2015). A forecast may therefore place an eddy correctly at the surface and still get "
      "its interior wrong, or the reverse, and current metrics would not show it. Argo profiles are too sparse to "
      "verify single eddies, but composites in eddy coordinates recover the mean vertical structure of eddy "
      "populations (Chaigneau et al., 2011; Zhang et al., 2013)."),
    P("Two recent studies frame this work. Sun et al. (2017) built Argo composites of eddies in the Kuroshio Extension "
      "for 1999-2013 and showed that their temperature, salinity and density anomalies reach about 800 m, with maxima "
      "near 300-400 m; this is the observed structure a forecast has to reproduce. Zu et al. (2026) evaluated three AI "
      "ocean forecasts in the northwestern Pacific and found that low point-wise errors can coexist with dynamical "
      "imbalance and suppressed fine-scale variance; their consistency tests use geostrophic balance and stratification "
      "over the whole domain, not eddies. To our knowledge, no study has verified the subsurface structure of forecast "
      "eddies with Argo, or compared a surface-only with a subsurface evaluation of the same forecasts."),
    P("Here we ask: <b>how well do AI and physics-based ocean forecasts reproduce the observed subsurface structure of "
      "mesoscale eddies over 1-9 day lead times?</b> We use the Kuroshio Extension in 2024, where eddies are strong and "
      "Argo sampling is dense, and the public OceanBench archive of forecasts, so that no model is run by us. Two "
      "outcomes were plausible a priori: AI forecasts could weaken or smooth the eddy interior because their training "
      "losses favor smooth fields, or they could match the physics-based system because they are trained on "
      "eddy-resolving reanalyses. The evaluation has two steps: we first assess the forecasts from sea level alone, as "
      "eddy verification usually does, then below the surface with Argo, and ask whether the two lead to the same "
      "conclusion.")]

s += [P("2 Data and Methods", h1), P("2.1 Forecasts", h2), P(
    "Forecasts come from the OceanBench archive (Mercator Ocean; El Aouni et al., 2025a), which holds weekly runs started each Wednesday from "
    "GLO12 nowcasts and forced by operational atmospheric forecasts (Table 1). We use all 52 runs of 2024 for GLO12, "
    "WenHai, XiHe, GLONET and LangYa. The AI runs start from the GLO12 nowcast of the day before the run date, whereas "
    "the GLO12 file starts one day later with its own analysis. The AI systems were trained on the GLORYS12 reanalysis "
    "for periods ending before 2024: XiHe on 1993-2020 (Wang et al., 2024), LangYa on 1993-2019 (Yang et al., 2026), "
    "GLONET on 1993-2017 or 1993-2020 (El Aouni et al., 2025b; the two versions in its documentation differ) and "
    "WenHai on 1993-2018 (Cui et al., 2025). The 2024 evaluation is therefore out of sample for all four AI systems. To compare systems at the same information age, every "
    "system is scored at lead = valid date minus its own initial date (1-9 days; 1-7 for LangYa). The persistence "
    "forecast holds the AI initial state (the GLO12 nowcast of the day before the run date) fixed, so it shares the AI "
    "lead definition. Lead 0 is never scored because the initial state already contains the Argo data."),
    table([["System", "Type", "Grid", "Levels in 0-541 m / 100-400 m", "Leads scored"],
           ["GLO12", "NEMO with data assimilation", "1/12°", "32 / 8", "1-9 d"],
           ["WenHai", "AI (Cui et al., 2025)", "1/12°", "22 / 8", "1-9 d"],
           ["XiHe", "AI (Wang et al., 2024)", "1/12°", "22 / 8", "1-9 d"],
           ["GLONET", "AI (El Aouni et al., 2025b)", "1/4°", "9 / 4", "1-9 d"],
           ["LangYa", "AI (Yang et al., 2026)", "1/12°", "32 / 8", "1-7 d"],
           ["Persistence", "GLO12 nowcast held fixed", "1/12°", "32 / 8", "1-9 d"]],
          [24 * mm, 52 * mm, 16 * mm, 38 * mm, 22 * mm]),
    P("<b>Table 1.</b> Forecast systems. All AI systems start from GLO12 nowcasts. Strength and accuracy measures use "
      "100-400 m, which contains both observed eddy cores (220 m and 350 m); the full-column composites use 0-541 m "
      "(Section 3.2), and the steric test (Section 2.5) uses 13 of the 52 runs.", cap)]

s += [P("2.2 Observations and eddy detection", h2), P(
    "Eddies are detected daily in absolute dynamic topography from the Data Unification and Altimeter Combination "
    "System (DUACS), distributed by the Copernicus Marine Environment Monitoring Service (CMEMS) as a multi-year L4 "
    "product (Taburet et al., 2019; E.U. Copernicus Marine Service Information, 2024), with py-eddy-tracker 3.6.1 (Mason et al., 2014), following the AVISO META practice (Pegliasco et al., "
    "2022): fields are averaged to 1/4°, high-pass filtered with a 700 km Bessel filter, and closed contours are "
    "searched every 0.002 m. The same detector is applied to forecast sea surface height, so observed and forecast "
    "eddies are found the same way. The observed maps contain a median 172 eddies (71 with radius ≥ 50 km and "
    "amplitude ≥ 5 cm, the eddies used here)."),
    P("Argo profiles (Argo, 2000) were taken from the Ifremer ERDDAP server with adjusted values in delayed or "
      "adjusted mode, quality flags 1-2 and good position and time, converted to potential temperature with the Thermodynamic Equation of Seawater 2010 (TEOS-10) "
      "(McDougall & Barker, 2011) and interpolated to 10 m levels. Of 6,074 profiles in 25-45°N, 130-170°E during 2024, "
      "749 fall inside strong anticyclones and 1,092 inside strong cyclones (Figure 1); in-eddy profiles come from "
      "115 floats. Each profile is assigned to the largest observed eddy contour that contains it.")]

s += [fig("fig1_map.png", 150, "<b>Figure 1.</b> Study region with 2024 mean DUACS absolute dynamic topography "
          "(contours every 0.1 m) and the Argo profiles used, colored by the observed eddy that contains them.")]

s += [P("2.3 Anomalies, sampling and subsurface measures", h2), P(
    "Observed and forecast temperatures are expressed as anomalies from the same reference: the World Ocean Atlas 2023 (WOA23) monthly 0.25° "
    "climatology (Locarnini et al., 2024) plus a local background, the median anomaly of outside-eddy Argo profiles "
    "within 5° and 15 days. The background removes the large-scale 2024 warm anomaly, which otherwise makes cyclones "
    "appear warm; a Roemmich-Gilson monthly Argo field (Roemmich & Gilson, 2009) retains about half of each eddy's own "
    "anomaly in this region and was rejected. The salinity reference is the local outside-eddy Argo background alone. "
    "Potential density σ<sub>0</sub> is computed with TEOS-10 from potential temperature and practical salinity for Argo and "
    "for each forecast, and its reference is likewise its outside-eddy Argo background. Profiles are used from 10 to "
    "500 m, the range of the Argo profiles."),
    P("Forecasts are interpolated to each profile's position, valid day and depths (point sampling). Because a small "
      "position error otherwise counts twice (the double penalty; Crocker et al., 2020), we also sample each forecast "
      "at the same relative position inside the matched forecast eddy (displacement-corrected sampling): the forecast "
      "eddy of the same polarity whose center lies inside the observed eddy, with the offset scaled by the radius ratio "
      "(clipped to 0.5-2; Figure 2a). Figure 2b shows the anomaly definition and the depth layers used."),
    P("The primary measure of eddy strength is the regression slope through the origin of forecast on observed 100-400 m "
      "mean anomaly across all profiles of one eddy type and lead group; 1 means the forecast keeps the full observed "
      "anomaly. The same slope is computed for the 10-100 m and 400-500 m layers. Vertical structure is summarized by "
      "the anomaly-weighted mean depth of the composite over 100-400 m. Accuracy is measured by the profile root-mean-square error (RMSE) over "
      "100-400 m, by the continuous ranked probability score (CRPS; Hersbach, 2000) of the 100-400 m mean temperature "
      "with a 13-point neighborhood within 25 km (High Resolution Assessment, HiRA; Mittermaier, 2014), and by the win rate, the share of profiles "
      "at which a system is closer to Argo than persistence."),
    P("Confidence intervals are 95% block-bootstrap intervals with floats as blocks (1,000 resamples). AI systems and "
      "persistence share profile-lead pairs and are compared paired; GLO12 never shares a pair with them at equal "
      "information age and is compared unpaired. P-values are Holm-corrected within each comparison family (Holm, "
      "1979). A difference is called robust only if it holds with floats, observed eddy-weeks and calendar weeks as "
      "resampling units and keeps its sign when any one month is left out. Two checks bound the method error: at lead 0 "
      "the GLO12 initial state matches 87% of observed eddies with a median center error of 27 km, the floor set by the "
      "detection itself, and a synthetic forecast equal to the observed anomaly plus 0.5 °C noise returns a slope of "
      "1.00.")]
s += [fig("fig_schematic.png", 160, "<b>Figure 2.</b> Method. (a) Plan view: an Argo profile inside an observed "
          "eddy (DUACS contour) and the matched forecast eddy of the same sign whose center lies within the observed "
          "radius. Point sampling takes the forecast at the Argo position (square); displacement-corrected sampling takes "
          "it at the same relative position inside the forecast eddy, with the offset scaled by the radius ratio "
          "(diamond). (b) Section through an anticyclone: sea level, isotherms, the Argo column (10-500 m), the forecast "
          "column (0-541 m) and the layers used; anomalies are relative to WOA23 plus the local outside-eddy Argo "
          "background (temperature) or to the background alone (salinity, potential density). Schematic, not to scale.")]

s += [P("2.4 Surface scores and the surface-subsurface ranking", h2), P(
    "To reproduce the usual surface-only evaluation we use five sea-level scores against DUACS, similar to published "
    "eddy verification of forecasts (e.g. Zhang et al., 2026): (1) the surface strength, the regression slope through "
    "the origin of the forecast's eddy-scale sea level anomaly η' (Section 2.5) on the observed one at the in-eddy "
    "profiles; (2) the root-mean-square error of η' at these profiles; (3) the share of observed eddies matched by a "
    "forecast eddy of the same polarity whose center lies inside the observed eddy; (4) the surface amplitude ratio of "
    "matched eddies, the summed detector amplitude of the forecast eddies over that of the observed eddies; and (5) the "
    "mean distance between matched centers."),
    P("To ask whether surface and subsurface evaluations reach the same conclusion, we rank the five systems twice on "
      "identical pairs: in-eddy profiles whose profile, run and valid day exist for every system and for persistence, "
      "within the first seven days of the AI runs (AI leads 2-7, GLO12 leads 1-6). The surface view uses scores (2)-(5); "
      "the subsurface view uses four Argo scores: the departure of the strength from 1, the departure of the 100-400 m "
      "heat content ratio from 1, the 100-400 m profile RMSE and the win rate against persistence. Each system is ranked "
      "on each score and the four ranks of a view are averaged. Scores, ranking and decision rule were fixed before "
      "computing: the views differ if they name different best systems or if the 95% interval of Kendall's τ between "
      "the two mean-rank orders includes zero (1,000 float bootstrap resamples). Rankings are made per eddy type and for "
      "all eddies. Two checks repeat the test at equal information age (each system at its own leads 1-7) and for the "
      "four systems without LangYa at leads 1-9.")]

s += [P("2.5 Sea level-subsurface coupling and steric consistency", h2), P(
    "At every in-eddy profile we compute the local sea surface height anomaly η' (the field minus a Gaussian "
    "large-scale part with a standard deviation of 130 km, like the eddy filter) and the 100-400 m mean temperature anomaly T', for DUACS "
    "and Argo and for each forecast's own sea surface height and temperature. The coupling coefficient dT'/dη' is the "
    "regression slope of T' on η'. To test whether a forecast's subsurface error follows from its surface error, we "
    "regress the subsurface error (T'<sub>f</sub> − T'<sub>o</sub>) on the surface error (η'<sub>f</sub> − η'<sub>o</sub>) and report the explained variance R<super>2</super> "
    "and the residual standard deviation SD(T'<sub>f</sub> − T'<sub>o</sub>) × (1 − R<super>2</super>)<super>1/2</super>. The heat content anomaly is "
    "Q' = ρc<sub>p</sub> times the depth integral of T' over 100-400 m (ρc<sub>p</sub> = 4.09 × 10<super>6</super> J m<super>−3</super> "
    "K<super>−1</super>)."),
    P("A steric test checks each forecast against itself, without observations. For 13 runs (every fourth week) and two "
      "valid days per run (day 1 and day 7; day 6 for LangYa), we compute from each forecast's own potential temperature "
      "and salinity the steric height of the 0-541 m column (TEOS-10), and its thermosteric and halosteric parts. Steric "
      "height and sea surface height are averaged to 1/4° and high-passed with the same filter as η'. Over all ocean "
      "points deeper than 541 m we report the share of sea level variance not explained by the steric height "
      "(1 − r<super>2</super>) and the amplitude ratio SD(steric height)/SD(sea level), and compare each AI system with "
      "GLO12 on the same runs (bootstrap over runs). Sea level not explained by the upper 541 m includes deeper and "
      "barotropic contributions, so the difference from GLO12 matters more than the absolute value. The test is repeated "
      "for the same runs in a Gulf Stream box of the same size (25-45°N, 80-40°W).")]

s += [P("3 Results", h1), P("3.1 A surface-only evaluation favors most AI systems", h2), P(
    "Judged from sea level alone, as eddy forecasts are usually verified, three of the four AI systems look as good as "
    "or better than the physics-based GLO12, and only XiHe is clearly worse (Table 2; Figure 3, left column). GLO12, "
    "WenHai, GLONET and LangYa keep 0.86-0.88 of the anticyclone and 0.89-0.92 of the cyclone sea-level signal, as "
    "much as persistence, and match 71-84% of the observed anticyclones and 84-93% of the cyclones. WenHai and GLONET "
    "have a smaller sea-level error than GLO12 for both eddy types."),
    P("XiHe keeps only 0.77 and 0.71 of the sea-level signal, matches 58% and 73% of the eddies and keeps 56% and 66% of "
      "their surface amplitude. The following sections test this surface verdict below the surface."),
    table([["System", "η' strength<br/>AC / C", "η' RMSE (cm)<br/>AC / C", "Eddies matched<br/>AC / C",
            "Amplitude ratio<br/>AC / C", "Center distance (km)<br/>AC / C"],
           ["GLO12", "0.87 / 0.91", "8.2 / 7.8", "81% / 92%", "0.82 / 0.93", "35 / 28"],
           ["WenHai", "0.88 / 0.91", "7.7 / 7.1", "82% / 92%", "0.83 / 0.90", "32 / 25"],
           ["XiHe", "0.77 / 0.71", "9.6 / 10.0", "58% / 73%", "0.56 / 0.66", "37 / 25"],
           ["GLONET", "0.86 / 0.89", "7.5 / 7.4", "71% / 84%", "0.78 / 0.92", "35 / 25"],
           ["LangYa", "0.88 / 0.92", "8.4 / 6.8", "84% / 93%", "0.85 / 0.92", "33 / 27"],
           ["Persistence", "0.87 / 0.92", "-", "-", "-", "-"]],
          [22 * mm, 27 * mm, 29 * mm, 29 * mm, 29 * mm, 34 * mm]),
    P("<b>Table 2.</b> Surface eddy scores against DUACS (AC = anticyclones, C = cyclones). η' strength: regression "
      "slope through the origin of forecast on observed eddy-scale sea level at the in-eddy profiles, all leads. The "
      "other scores use the identical pairs of the ranking test (Section 2.4; AI leads 2-7, GLO12 1-6): root-mean-square "
      "error of η', share of observed eddies matched by a forecast eddy, ratio of summed forecast to summed observed "
      "detector amplitude of matched eddies, and mean center distance of matched eddies.", cap)]
s += [fig("fig3_strength.png", 150, "<b>Figure 3.</b> Strength of the eddy signal at the surface (left: eddy-scale sea "
          "level η' against DUACS) and below it (right: 100-400 m mean temperature anomaly against Argo), on the same "
          "in-eddy profiles with point sampling, by lead group and over all leads; persistence in the bottom row. "
          "Strength is the regression slope through the origin of forecast on observed anomaly (1 = the full observed "
          "anomaly). LangYa's 7-9 day group contains lead 7 only.")]

s += [P("3.2 Below the surface, XiHe and GLONET cyclones are the weakest", h2), P(
    "Below the surface the forecasts keep 85-92% of the observed 100-400 m temperature anomaly, but XiHe cyclones keep "
    "only 74-75% and GLONET cyclones 79-81% (Figure 3, right column). Salinity and potential density show the "
    "same two deficits (Figure 4, Table S1). The two columns of Figure 3 thus differ: GLONET keeps 0.89 of the cyclone "
    "sea-level signal but 0.79 of the interior, whereas XiHe keeps 0.77 of the anticyclone sea-level signal but 0.87 "
    "of the interior."),
    P("The observed composites define the target (Figure 4). The anticyclone is 2.2 °C warmer than its surroundings "
      "over 100-400 m, with its core at 220 m; the cyclone is 2.3 °C colder, with its core at 350 m. Salinity follows "
      "temperature (+0.08 and -0.18 psu), with its extremum above the temperature extremum (160 m and 300 m), and "
      "potential density has the opposite sign (-0.26 and +0.36 kg m<super>−3</super>), so temperature controls the density anomaly. "
      "This agrees with the 1999-2013 Argo composite of Sun et al. (2017) for the same region, except that their "
      "anticyclone core is deeper (about 410 m), possibly because they used longer-lived eddies detected from "
      "geostrophic velocity and a wider background. All forecast composites have the observed shape and sign but a "
      "smaller amplitude.")]
s += [fig("fig2_composites.png", 160, "<b>Figure 4.</b> Full-year composite anomaly profiles from 10 to 500 m of "
          "temperature (left), salinity (middle) and potential density σ<sub>0</sub> (right) inside anticyclones (top) and "
          "cyclones (bottom), for Argo (black) and each forecast at the same in-eddy profiles (all 52 runs, all leads, "
          "point sampling; about 900 anticyclone and 1,300 cyclone pairs per system); persistence dashed. Shading: "
          "near-surface layer (0-100 m, blue) and the 100-400 m layer of the strength measures (gray); thin gray lines: 95% "
          "float-bootstrap interval of the Argo mean (dotted), wide because a few floats in long-lived eddies contribute many "
          "profiles (forecast-minus-Argo comparisons use the same profiles and are much narrower; Table 3). GLONET has "
          "only three levels above 100 m (0.5, 47 and 92 m), so its near-surface profiles are coarse. Displacement-corrected "
          "values are given in Table 3.")]

s += [P("The XiHe cyclone deficit is the only robust difference between systems (Table S2). XiHe cyclones are 0.13 "
        "weaker than both GLO12 and persistence for every resampling unit and with any month left out (an example "
        "section is shown in Figure S1). The deficit remains with displacement-corrected sampling (0.75), which uses only "
        "the eddies XiHe keeps, so even those have lost a quarter of their anomaly. XiHe also misses eddies: it matches "
        "65% of the observed in-eddy profiles with a forecast eddy, against 78-89% for the other systems (Table 3)."),
      P("No AI system differs from GLO12 in anticyclone strength. WenHai keeps anticyclones better than persistence at "
        "7-9 days (+0.11), because persistence decays as the real eddy moves away. The GLONET cyclone deficit relative "
        "to persistence (-0.08) is borderline."),
    table([["System", "Anticyclones point", "Anticyclones displ.-corr.", "Cyclones point", "Cyclones displ.-corr.", "Eddy matched"],
           ["GLO12", "0.88 [0.77, 0.95]", "0.91 [0.81, 0.95]", "0.87 [0.78, 0.89]", "0.90 [0.79, 0.94]", "87%"],
           ["WenHai", "0.90 [0.83, 0.94]", "0.92 [0.86, 0.95]", "0.85 [0.78, 0.86]", "0.88 [0.81, 0.91]", "87%"],
           ["XiHe", "0.87 [0.75, 0.94]", "0.92 [0.85, 0.97]", "<b>0.74 [0.71, 0.81]</b>", "<b>0.75 [0.73, 0.81]</b>", "65%"],
           ["GLONET", "0.87 [0.79, 0.91]", "0.88 [0.83, 0.92]", "0.79 [0.76, 0.86]", "0.81 [0.78, 0.88]", "78%"],
           ["LangYa", "0.88 [0.81, 0.91]", "0.89 [0.83, 0.92]", "0.88 [0.84, 0.90]", "0.88 [0.80, 0.91]", "89%"],
           ["Persistence", "0.87 [0.80, 0.92]", "0.90 [0.84, 0.94]", "0.87 [0.83, 0.89]", "0.92 [0.80, 0.96]", "89%"]],
          [21 * mm, 30 * mm, 32 * mm, 30 * mm, 32 * mm, 20 * mm]),
    P("<b>Table 3.</b> Subsurface strength (regression slope of forecast on observed 100-400 m anomaly, all leads) with "
      "95% float-bootstrap intervals. 1 = observed strength. n = 741-952 pairs for anticyclones and 1,073-1,378 for "
      "cyclones (point sampling). Eddy matched: share of in-eddy profiles (all leads 1-9, both eddy types) "
      "whose observed eddy has a matched forecast eddy; Table 2 instead counts eddies, per eddy type, on the ranking pairs.", cap)]

s += [P("The layers do not rank the systems the same way (Table S1). Near the surface (10-100 m) every system keeps "
        "less of the cyclone anomaly (0.64-0.76) than below it, and there GLONET keeps the most, although it has only "
        "three levels above 100 m. At 400-500 m XiHe and GLONET cyclones remain the weakest. In density, XiHe and "
        "GLONET cyclones keep 0.79 and 0.85 at 100-400 m against 0.88-0.90 for the other systems. All statistics use "
        "100-400 m because this layer holds both observed cores and avoids the seasonal mixed layer; the cyclone "
        "anomaly is still about -2.0 °C at 500 m, so its deepest part lies below the deepest AI levels (541-644 m)."),
      P("The forecasts place the anomaly at the right depth and lose heat in proportion to strength. The "
        "anomaly-weighted mean depth over 100-400 m differs from Argo by at most 2 m in anticyclones and by 1.5-7 m "
        "(deeper) in cyclones for every system, persistence included, less than the 10 m level spacing; no forecast "
        "makes eddies shallower. The observed eddies carry +269 and -286 kJ cm<super>−2</super> over 100-400 m; the "
        "forecasts underestimate this by 10-19%, and XiHe cyclones by 26%."),
      P("Salinity gives the same picture with less certainty (Figure S2). In cyclones GLO12, WenHai, LangYa and "
        "persistence keep 0.89-0.90 of the observed anomaly, against 0.83 for XiHe and 0.82 for GLONET, which also has "
        "a higher RMSE; in anticyclones no system differs from GLO12. The salinity anomaly of anticyclones is small "
        "(+0.08 psu, as in Sun et al., 2017) and varies in sign between eddies (20% of the profiles are fresher than "
        "their surroundings, against 13% of cyclone profiles saltier), consistent with salinity anomalies in this "
        "region reflecting water of different origin (e.g. Nagano et al., 2014); this makes the anticyclone salinity "
        "strength uncertain. Salinity is reported separately and is not part of the ranking test, whose scores were "
        "fixed before computing.")]

s += [P("3.3 Lower profile RMSE does not mean a better eddy interior", h2), P(
    "Point-wise accuracy scores favor the AI systems, but not the ones with the best eddy interior. From day 5 onward "
    "the AI systems have lower 100-400 m profile RMSE (1.00-1.31 °C) than GLO12 (1.23-1.44 °C), in line with published "
    "bulk scores, yet XiHe, with among the lowest RMSE at 7-9 days, has the weakest cyclones. Biases are within "
    "±0.13 °C."),
    P("Against persistence only WenHai stands out (Figure 5). Inside anticyclones it is closer to Argo than "
      "persistence in 57% of cases at 7-9 days and has a lower CRPS (-0.17 °C), whereas GLONET loses to persistence in "
      "58-59% of cases inside and outside eddies. Within six days no system beats persistence by much, because the "
      "subsurface anomaly changes slowly. Heat-content errors at single profiles (95-192 kJ cm<super>−2</super>) are as "
      "large as the eddy signal itself, so these forecasts can be judged on composites but not on single eddies.")]
s += [fig("fig5_win_rate.png", 155, "<b>Figure 5.</b> Win rate against persistence (share of profiles at which the "
          "system is closer to Argo over 100-400 m, same profile, run and valid day), by lead group and over all leads. "
          "Blue: beats persistence; red: loses to it; 50% = no better than persistence. Bold with * marks a 95% "
          "float-bootstrap interval that excludes 50%.")]

s += [P("3.4 Surface and subsurface evaluations reach different verdicts", h2), P(
    "A surface-only and a subsurface evaluation agree on the best and worst systems only when eddy types are pooled; "
    "within each eddy type they disagree, and they disagree on whether AI beats the physics-based system (Figures 6 "
    "and 7, Table 4)."),
    P("For matched eddies, surface amplitude does not predict subsurface strength (Figure 6). XiHe anticyclones keep "
      "only 41-54% of the observed detector amplitude yet 0.92-0.93 of their interior, as much as any system; GLONET "
      "cyclones keep a near-normal surface amplitude (0.90) but only 0.78-0.82 of their interior. Across systems and "
      "lead groups the two are correlated for cyclones (Spearman 0.75, p &lt; 0.01) but not for anticyclones (0.09, "
      "p = 0.74).")]
s += [fig("fig4_surface_subsurface.png", 145, "<b>Figure 6.</b> Surface amplitude ratio against subsurface strength "
          "(displacement-corrected) for matched eddies, one point per system over all leads, with 95% float-bootstrap "
          "intervals on both axes. Gray lines mark perfect agreement; the dotted line marks equal loss at the surface and "
          "below it. XiHe anticyclones lose half of their surface amplitude but keep their interior.")]
s += [P("Ranked on identical pairs by four surface and four subsurface scores (Section 2.4), the views agree over all "
        "eddies (Kendall τ +0.67 [+0.32, +1.00]): WenHai is best and XiHe worst in both (Figure 7). Within eddy "
        "types they separate. For anticyclones (τ 0.00) XiHe moves from last at the surface to second below it, "
        "and LangYa from second to last; for cyclones (τ +0.67) GLONET falls from joint second to fourth. By the "
        "rule fixed in advance the views therefore differ for each eddy type, and pooling hides opposite moves."),
      P("The views also disagree on the AI advance. At the surface three of the four AI systems rank above GLO12; "
        "below the surface only WenHai does consistently (at equal information age LangYa, whose fields barely evolve, "
        "also does). Both checks keep this verdict (Table 4). Which system is best is itself uncertain: the two views "
        "name the same best system in only 48-58% of resamples."),
    table([["System", "Anticyclones<br/>surface / subsurface", "Cyclones<br/>surface / subsurface", "All eddies<br/>surface / subsurface"],
           ["GLO12", "3.00 / 3.38", "3.00 / 2.50", "3.50 / 2.25"],
           ["WenHai", "1.75 / 1.25", "2.75 / 2.50", "1.75 / 1.75"],
           ["XiHe", "5.00 / 3.12", "4.50 / 4.75", "4.75 / 4.75"],
           ["GLONET", "3.25 / 3.50", "2.75 / 4.25", "3.25 / 4.00"],
           ["LangYa", "2.00 / 3.75", "2.00 / 1.00", "1.75 / 2.25"],
           ["Kendall τ [95% CI]", "0.00 [-0.32, +0.80]", "+0.67 [+0.00, +0.95]", "+0.67 [+0.32, +1.00]"],
           ["Same best system (resamples)", "58%", "54%", "48%"],
           ["Verdict (rule fixed in advance)", "differ", "differ", "agree"],
           ["Check: equal information age, τ", "+0.44 [-0.32, +0.89]", "+0.53 [+0.00, +1.00]", "+0.74 [+0.40, +1.00]"],
           ["Check: four systems, 1-9 d, τ", "+0.33 [+0.00, +1.00]", "+0.18 [+0.00, +1.00]", "+0.67 [+0.33, +1.00]"]],
          [46 * mm, 40 * mm, 40 * mm, 40 * mm]),
    P("<b>Table 4.</b> Mean rank (1 = best) of each system over four surface scores against DUACS and four subsurface "
      "scores against Argo, on identical in-eddy pairs within the first seven days of the AI runs (AI leads 2-7, "
      "GLO12 1-6). The last two rows repeat the test at equal information age and for four systems at 1-9 days.", cap)]
s += [fig("fig9_rank.png", 150, "<b>Figure 7.</b> Place of each system (1 = best of five; ties share a place) by "
          "surface scores against DUACS and by subsurface scores against Argo, for anticyclones, cyclones and all eddies, "
          "from the mean ranks in Table 4. Arrows mark a move of one place or more below the surface. Kendall's τ "
          "between the two orders with its 95% float-bootstrap interval is given above each panel.")]

s += [P("3.5 Mechanism: XiHe and GLONET decouple sea level from their interior", h2), P(
    "XiHe and GLONET carry subsurface errors that their surface errors do not show, and their sea level drifts away "
    "from the density of their own water column during the forecast. GLO12, WenHai and LangYa do neither (Figures 8 "
    "and 9, Tables S3 and S4)."),
    P("On average the forecasts keep the observed link between sea level and subsurface heat. Argo and DUACS give "
      "0.140 °C of 100-400 m anomaly per centimeter of sea level in anticyclones and 0.126 °C/cm in cyclones, and every "
      "forecast is within 0.011 °C/cm of these values, except GLONET cyclones (0.096 °C/cm, 24% less; Figure 8a)."),
    P("The errors, however, are linked less tightly. In persistence and GLO12 the surface error explains 47-59% of the "
      "subsurface error variance; in the AI systems this share is lower, by 0.05-0.06 for WenHai and LangYa and by "
      "0.11-0.20 for XiHe and GLONET (Table S3, Figure 8b)."),
    P("A lower share can also come from smaller total errors, so we compare the residual standard deviation, the part "
      "of the subsurface error unrelated to the surface error (Figure 8c). XiHe and GLONET carry 0.06-0.08 °C more of "
      "it than persistence (0.76 °C), already at 1-3 days; WenHai and LangYa do not (-0.05 and -0.01 °C), so their "
      "lower share reflects smaller errors. Real decoupling is therefore found only in XiHe and GLONET."),
    P("The two systems decouple in different ways. XiHe anticyclones carry 13% more heat per centimeter of their own "
      "sea level than observed (ratio 1.13 [1.07, 1.19]): their sea level is weakened more than their interior, which "
      "is why their detector amplitude is so low (Section 3.4). GLONET flattens the cold core of cyclones (0.80 of the "
      "observed anomaly in the core, r/R &lt; 0.5, against 0.97 at the rim) without flattening their sea level. Most "
      "of this core deficit is a grid effect: GLO12 averaged to GLONET's 1/4° grid and levels weakens from 0.87 to "
      "0.82, and GLONET's remaining deficit relative to it is not significant.")]
s += [fig("fig7_coupling.png", 150, "<b>Figure 8.</b> (a) Coupling coefficient dT'/dη' (regression with intercept, "
          "100-400 m) in each forecast (dots, 95% float-bootstrap intervals) and in Argo with DUACS at the same profiles "
          "(bars). (b) Share of the forecast's subsurface error variance explained by its surface error. (c) Residual "
          "standard deviation SD(dT') × (1 − R<super>2</super>)<super>1/2</super>, the subsurface error not related to the surface "
          "error (°C). All leads, point sampling; 95% float-bootstrap intervals.")]

s += [P("The steric test confirms the decoupling with the forecasts alone (Figure 9, Table S4). In GLO12, 13% of the "
        "eddy-scale sea level variance in the Kuroshio Extension is not explained by the steric height of its own "
        "upper 541 m, at day 1 and at day 7 alike; the rest is carried by deeper layers and barotropic flow. WenHai "
        "and LangYa stay within 0.4 percentage points of this, although LangYa's fields barely change during the "
        "forecast (its sea level changes by 0.9 cm RMS from day 1 to day 6, against 3.9-7.0 cm in the other systems), "
        "so its consistency is weak evidence. XiHe and GLONET start close to GLO12 but drift: by day 7 the unexplained "
        "share is 20% and 25%."),
      P("Their drift differs in kind. XiHe's sea level is damped relative to its own interior from day 1 (amplitude "
        "ratio of steric height to sea level 9% above GLO12, mainly thermosteric), the same offset as in its "
        "anticyclones. GLONET keeps the amplitudes, but its sea level and interior density anomalies no longer "
        "coincide in space (correlation 0.87 against 0.93 at day 7), consistent with its flattened cyclone cores."),
      P("The same test in the Gulf Stream reproduces the pattern: relative to GLO12, the unexplained share grows by "
        "10 points in XiHe and 16 points in GLONET from day 1 to day 7, and not in WenHai or LangYa (Table S4). GLO12 "
        "averaged to GLONET's grid does not drift in either region, so GLONET's drift is not a resolution effect.")]
s += [fig("fig8_steric.png", 150, "<b>Figure 9.</b> Steric consistency of each forecast with itself in the Kuroshio Extension (a, b) and the "
          "Gulf Stream (c, d): (a, c) share of eddy-scale sea level variance not explained by the steric height of its own "
          "0-541 m temperature and salinity, and (b, d) amplitude ratio SD(steric height)/SD(sea level), at day 1 (open) "
          "and day 7 (filled; LangYa day 6), joined by an arrow. Means over 13 runs with 95% bootstrap intervals over runs; paired "
          "differences from GLO12 are given in Table S4.")]

s += [P("4 Discussion", h1), P(
    "Surface scores are not a reliable guide to the eddy interior of AI forecasts, and the reason is physical. The AI "
    "systems keep the mean relation between sea level and subsurface heat (Figure 8a), but XiHe and GLONET carry "
    "subsurface errors that are not tied to their surface errors, which GLO12 does not. In a physics-based model, "
    "hydrostatic and geostrophic balance bind sea level to the density of the water column, so an interior error "
    "usually shows at the surface. An AI model has no such constraint and can predict surface and interior fields that "
    "are each plausible but inconsistent at a given place and time. The steric test shows that this happens in XiHe and "
    "GLONET during the forecast, while WenHai keeps the consistency as well as GLO12 does, which shows that it can be "
    "learned. LangYa also keeps it, but its fields stay close to the initial state, consistent with sea surface height "
    "being an input rather than a forecast target in its design (Yang et al., 2026)."),
    P("None of the four published architectures imposes hydrostatic balance, and none of the main papers reports an "
      "ablation that tests consistency between sea level and the interior. Their designs nevertheless match our results. "
      "WenHai forecasts daily tendencies that are added to the current state and is fine-tuned on 5-day rollouts (Cui et "
      "al., 2025), so small increments keep the balance of the initial analysis. XiHe predicts each lead directly with a "
      "mean-squared-error loss (Wang et al., 2024), which fits an offset present from day 1. GLONET rolls out full states "
      "day by day at 1/4° (El Aouni et al., 2025b), which fits a mismatch that grows with lead. Only the developers' "
      "ablations can test these hypotheses, and we recommend that such ablations include a steric consistency score. "
      "Consistency terms in training, for example between sea level and the depth-integrated density anomaly, could "
      "improve AI forecasts below the surface."),
    P("Our results agree with Zu et al. (2026), who found for WenHai and two regional AI systems that low point-wise "
      "errors can coexist with dynamical imbalance. Their geostrophic test checks a forecast everywhere without "
      "observations; our hydrostatic test and Argo composites link the imbalance to errors in the observed eddy interior. "
      "Both show that lower RMSE does not mean better structure: XiHe has among the lowest RMSE at 7-9 days but the "
      "weakest cyclones, consistent with the tendency of point-wise scores to favor smooth fields (the double penalty; "
      "Crocker et al., 2020)."),
    P("For evaluation practice, the ranking test (Section 3.4) is the most direct result. Pooled over all eddies, a "
      "surface evaluation picks the same best and worst systems as a subsurface one, but it hides opposite moves within "
      "eddy types and overstates the AI advance over GLO12. The two systems that move most, XiHe and GLONET, are the two "
      "that decouple sea level from their interior, so the disagreement follows from the physics rather than from "
      "chance. Evaluations of AI ocean forecasts should therefore report scores by eddy type and include at least one "
      "subsurface score; Argo composites in eddy coordinates make this possible without running any model."),
    P("Of the two a priori expectations, weaker AI eddies are found only for XiHe cyclones (and marginally GLONET "
      "cyclones), and shallower AI eddies are not found. The asymmetry between eddy types may reflect the deeper cyclone "
      "cores (350 m against 220 m), but one year of data cannot test this. XiHe's weak cyclones come from smoothing of "
      "the sea surface height field carried consistently into the interior: it keeps the observed coupling but only "
      "72-76% of the eddy sea level signal, and it misses a third of the eddies. Persistence remains a strong baseline "
      "below the surface within six days, as also found by Zhang et al. (2026), because the subsurface anomaly changes "
      "slowly."),
    P("Limitations. (1) One year and one region for the Argo verification (the steric test is repeated in the Gulf "
      "Stream); 2023 and 2025 can be added. (2) The salinity reference is the outside-eddy Argo background only, and "
      "salinity is not part of the ranking test. (3) Statistics use 100-400 m; the other layers are shown but not "
      "tested, and cyclone anomalies below 500 m are not assessed. (4) Eddies without a surface signal are missed, and "
      "amplitude ratios are relative to DUACS, which is itself smoothed. (5) GLO12 is compared unpaired because of its "
      "different initial date. (6) Displacement-corrected results use only eddies that the forecast found; "
      "point-sampling results do not have this bias. (7) All AI systems were trained on reanalyses ending in "
      "2017-2020, so 2024 is out of sample.")]

s += [P("5 Conclusions", h1), P(
    "In the Kuroshio Extension in 2024, AI and physics-based forecasts keep 85-92% of the observed subsurface eddy "
    "temperature anomaly over 1-9 days (XiHe and GLONET cyclones 74-81%), and none makes eddies shallower. XiHe reproduces cyclones about 13% weaker than "
    "GLO12 and persistence, and WenHai is the only system that clearly beats persistence for anticyclones at 7-9 "
    "days. The AI systems keep the mean relation between sea level and subsurface heat, but XiHe and GLONET carry "
    "0.06-0.08 °C of subsurface error unrelated to their surface errors, which the physics-based GLO12 does not, and "
    "their sea level drifts out of hydrostatic consistency with their own temperature and salinity within a week, "
    "in the Gulf Stream as in the Kuroshio Extension, so "
    "surface eddy amplitude and profile RMSE do not indicate which AI forecast gets the eddy interior right: ranked "
    "by surface and by subsurface scores, the systems agree on the best and worst only when eddy types are pooled. Argo "
    "composites in eddy coordinates provide a practical test for this, which new AI forecast systems can be checked "
    "against.")]

s += [P("Open Research", h1), P(
    "<b>Data Availability Statement.</b> The forecasts are from the public OceanBench archive (El Aouni et al., 2025a), read "
    "without login from https://s3.waw3-1.cloudferro.com/oceanbench-bucket/. Argo profiles are from the Argo Global Data "
    "Assembly Center (Argo, 2000), accessed through the Ifremer ERDDAP server. Absolute dynamic topography is the "
    "Copernicus Marine Service product SEALEVEL_GLO_PHY_L4_MY_008_047 (E.U. Copernicus Marine Service Information, "
    "2024). The temperature climatology is World Ocean Atlas 2023 (Locarnini et al., 2024)."),
    P("<b>Software Availability Statement.</b> Eddies were detected with py-eddy-tracker 3.6.1 (Mason et al., 2014), "
      "and seawater properties were computed with the Gibbs SeaWater (GSW) Oceanographic Toolbox (McDougall &amp; "
      "Barker, 2011). The Python code for all steps and the summary result tables behind the figures and tables are "
      "archived at Zenodo (Charaschimpleekul &amp; Lu, 2026) and are openly available without registration under a Creative Commons "
      "Attribution 4.0 International license; the per-profile pair tables are rebuilt by this code from the public "
      "inputs listed above.")]

s += [P("Conflict of Interest", h1), P("The authors declare there are no conflicts of interest for this manuscript.")]

s += [P("Acknowledgments", h1), P(
    "We thank Mercator Ocean International for the OceanBench forecast archive, the Argo Program, the Copernicus Marine "
    "Service and NOAA NCEI for the observations and climatology. [Funding sources to be added.]")]

s += [P("References", h1)]
refs = [
    "Argo (2000). Argo float data and metadata from Global Data Assembly Centre (Argo GDAC) [Dataset]. SEANOE. https://doi.org/10.17882/42182",
    "Chaigneau, A., Le Texier, M., Eldin, G., Grados, C., &amp; Pizarro, O. (2011). Vertical structure of mesoscale eddies in the eastern South Pacific Ocean: A composite analysis from altimetry and Argo profiling floats. <i>Journal of Geophysical Research</i>, <i>116</i>, C11025. https://doi.org/10.1029/2011JC007134",
    "Charaschimpleekul, P., &amp; Lu, L. (2026). PatthamonCharaschimpleekul/subsurface-eddy-forecast-eval: v1.0.1 (Version v1.0.1) [Software]. Zenodo. https://doi.org/10.5281/zenodo.24913005",
    "Chelton, D. B., Schlax, M. G., &amp; Samelson, R. M. (2011). Global observations of nonlinear mesoscale eddies. <i>Progress in Oceanography</i>, <i>91</i>(2), 167-216. https://doi.org/10.1016/j.pocean.2011.01.002",
    "Crocker, R., Maksymczuk, J., Mittermaier, M., Tonani, M., &amp; Pequignet, C. (2020). An approach to the verification of high-resolution ocean models using spatial methods. <i>Ocean Science</i>, <i>16</i>(4), 831-845. https://doi.org/10.5194/os-16-831-2020",
    "Cui, Y., Wu, R., Zhang, X., Zhu, Z., Liu, B., Shi, J., Chen, J., Liu, H., Zhou, S., Su, L., Jing, Z., An, H., &amp; Wu, L. (2025). Forecasting the eddying ocean with a deep neural network. <i>Nature Communications</i>, <i>16</i>, 2268. https://doi.org/10.1038/s41467-025-57389-2",
    "El Aouni, A., Gaudel, Q., Johnson, J. E., Regnier, C., Le Sommer, J., van Gennip, S., Fablet, R., Drevillon, M., Drillet, Y., &amp; Le Traon, P.-Y. (2025a). OceanBench: A benchmark for data-driven global ocean forecasting systems. In <i>Advances in Neural Information Processing Systems 38 (NeurIPS 2025), Datasets and Benchmarks Track</i>. https://openreview.net/forum?id=wZGe1Kqs8G",
    "El Aouni, A., Gaudel, Q., Regnier, C., Van Gennip, S., Le Galloudec, O., Drevillon, M., Drillet, Y., &amp; Lellouche, J.-M. (2025b). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>Journal of Geophysical Research: Machine Learning and Computation</i>, <i>2</i>, e2025JH000686. https://doi.org/10.1029/2025JH000686",
    "E.U. Copernicus Marine Service Information (CMEMS) (2024). Global ocean gridded L4 sea surface heights and derived variables reprocessed 1993 ongoing (SEALEVEL_GLO_PHY_L4_MY_008_047) [Dataset]. Marine Data Store. https://doi.org/10.48670/moi-00148",
    "Hersbach, H. (2000). Decomposition of the continuous ranked probability score for ensemble prediction systems. <i>Weather and Forecasting</i>, <i>15</i>(5), 559-570. https://doi.org/10.1175/1520-0434(2000)015&lt;0559:DOTCRP&gt;2.0.CO;2",
    "Holm, S. (1979). A simple sequentially rejective multiple test procedure. <i>Scandinavian Journal of Statistics</i>, <i>6</i>(2), 65-70.",
    "Locarnini, R. A., Mishonov, A. V., Baranova, O. K., Reagan, J. R., Boyer, T. P., Seidov, D., Wang, Z., Garcia, H. E., Bouchard, C., Cross, S. L., Paver, C. R., &amp; Dukhovskoy, D. (2024). <i>World Ocean Atlas 2023, Volume 1: Temperature</i> (NOAA Atlas NESDIS 89). NOAA National Centers for Environmental Information. https://doi.org/10.25923/54bh-1613",
    "Mason, E., Pascual, A., &amp; McWilliams, J. C. (2014). A new sea surface height-based code for oceanic mesoscale eddy tracking. <i>Journal of Atmospheric and Oceanic Technology</i>, <i>31</i>(5), 1181-1188. https://doi.org/10.1175/JTECH-D-14-00019.1",
    "McDougall, T. J., &amp; Barker, P. M. (2011). <i>Getting started with TEOS-10 and the Gibbs Seawater (GSW) Oceanographic Toolbox</i>. SCOR/IAPSO WG127. https://www.teos-10.org/pubs/Getting_Started.pdf",
    "Mittermaier, M. P. (2014). A strategy for verifying near-convection-resolving model forecasts at observing sites. <i>Weather and Forecasting</i>, <i>29</i>(2), 185-204. https://doi.org/10.1175/WAF-D-12-00075.1",
    "Nagano, A., Uehara, K., Suga, T., Kawai, Y., Ichikawa, H., &amp; Cronin, M. F. (2014). Origin of near-surface high-salinity water observed in the Kuroshio Extension region. <i>Journal of Oceanography</i>, <i>70</i>(4), 389-403. https://doi.org/10.1007/s10872-014-0237-5",
    "Pegliasco, C., Delepoulle, A., Mason, E., Morrow, R., Faugère, Y., &amp; Dibarboure, G. (2022). META3.1exp: A new global mesoscale eddy trajectory atlas derived from altimetry. <i>Earth System Science Data</i>, <i>14</i>(3), 1087-1107. https://doi.org/10.5194/essd-14-1087-2022",
    "Roemmich, D., &amp; Gilson, J. (2009). The 2004-2008 mean and annual cycle of temperature, salinity, and steric height in the global ocean from the Argo Program. <i>Progress in Oceanography</i>, <i>82</i>(2), 81-100. https://doi.org/10.1016/j.pocean.2009.03.004",
    "Ryan, A. G., Regnier, C., Divakaran, P., Spindler, T., Mehra, A., Smith, G. C., Davidson, F., Hernandez, F., Maksymczuk, J., &amp; Liu, Y. (2015). GODAE OceanView Class 4 forecast verification framework: Global ocean inter-comparison. <i>Journal of Operational Oceanography</i>, <i>8</i>(sup1), s98-s111. https://doi.org/10.1080/1755876X.2015.1022330",
    "Sun, W., Dong, C., Wang, R., Liu, Y., &amp; Yu, K. (2017). Vertical structure anomalies of oceanic eddies in the Kuroshio Extension region. <i>Journal of Geophysical Research: Oceans</i>, <i>122</i>(2), 1476-1496. https://doi.org/10.1002/2016JC012226",
    "Taburet, G., Sanchez-Roman, A., Ballarotta, M., Pujol, M.-I., Legeais, J.-F., Fournier, F., Faugère, Y., &amp; Dibarboure, G. (2019). DUACS DT2018: 25 years of reprocessed sea level altimetry products. <i>Ocean Science</i>, <i>15</i>(5), 1207-1224. https://doi.org/10.5194/os-15-1207-2019",
    "Wang, X., Wang, R., Hu, N., Wang, P., Huo, P., Wang, G., Wang, H., Wang, S., Zhu, J., Xu, J., Yin, J., Bao, S., Luo, C., Zu, Z., Han, Y., Zhang, W., Ren, K., Deng, K., &amp; Song, J. (2024). XiHe: A data-driven model for global ocean eddy-resolving forecasting. <i>arXiv</i>. https://doi.org/10.48550/arXiv.2402.02995",
    "Yang, N., Wang, C., Zhao, Z., Zhao, M., Zheng, H., Zhang, B., Wang, F., &amp; Li, X. (2026). LangYa: A large AI model for global ocean forecasting. <i>Science Bulletin</i>, <i>71</i>, 4516-4524. https://doi.org/10.1016/j.scib.2026.08.001",
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, <i>12</i>, eaeh9058. https://doi.org/10.1126/sciadv.aeh9058",
    "Zhang, Z., Zhang, Y., Wang, W., &amp; Huang, R. X. (2013). Universal structure of mesoscale eddies in the ocean. <i>Geophysical Research Letters</i>, <i>40</i>(14), 3677-3681. https://doi.org/10.1002/grl.50736",
    "Zu, Z., Yuan, Y., Ling, T., Chen, Z., Li, X., Li, Z., Wang, Q., Xia, J., Wang, J., Jia, Y., Wang, S., Zhang, Z.-Y., Pang, R., Lin, X., Zhang, Y., Mo, H., &amp; Li, A. (2026). A multidimensional evaluation framework for artificial intelligence-based ocean state forecasts. <i>arXiv</i>. https://doi.org/10.48550/arXiv.2611.04892"]
s += [Paragraph(r, ref) for r in refs]

s += [PageBreak(), P("Supporting Information", h1)]
s += [table([['Variable', 'System', 'AC 10-100', 'AC 100-400', 'AC 400-500', 'C 10-100', 'C 100-400', 'C 400-500'], ['T', 'GLO12', '0.85', '0.88', '0.86', '0.64', '0.87', '0.91'], ['', 'WenHai', '0.88', '0.90', '0.86', '0.67', '0.85', '0.90'], ['', 'XiHe', '0.80', '0.87', '0.88', '0.67', '0.74', '0.81'], ['', 'GLONET', '0.81', '0.87', '0.86', '0.76', '0.79', '0.85'], ['', 'LangYa', '0.89', '0.88', '0.85', '0.70', '0.88', '0.92'], ['', 'Persistence', '0.85', '0.87', '0.84', '0.72', '0.87', '0.91'], ['S', 'GLO12', '0.79', '0.83', '0.79', '0.85', '0.89', '0.92'], ['', 'WenHai', '0.81', '0.85', '0.82', '0.85', '0.89', '0.90'], ['', 'XiHe', '0.81', '0.86', '0.84', '0.75', '0.83', '0.89'], ['', 'GLONET', '0.82', '0.83', '0.68', '0.70', '0.82', '0.88'], ['', 'LangYa', '0.83', '0.84', '0.78', '0.87', '0.90', '0.90'], ['', 'Persistence', '0.79', '0.81', '0.76', '0.87', '0.90', '0.90'], ['σ<sub>0</sub>', 'GLO12', '0.86', '0.88', '0.86', '0.72', '0.90', '0.95'], ['', 'WenHai', '0.89', '0.90', '0.85', '0.73', '0.88', '0.94'], ['', 'XiHe', '0.80', '0.86', '0.84', '0.66', '0.79', '0.85'], ['', 'GLONET', '0.79', '0.83', '0.85', '0.72', '0.85', '0.91'], ['', 'LangYa', '0.91', '0.86', '0.84', '0.73', '0.90', '0.96'], ['', 'Persistence', '0.87', '0.87', '0.83', '0.76', '0.90', '0.95']], [20 * mm, 22 * mm] + [21 * mm] * 6),
    P("<b>Table S1.</b> Strength of each layer: regression slope through the origin of the forecast on the observed "
      "layer-mean anomaly (AC = anticyclones, C = cyclones), full year, all leads, point sampling. 95% float-bootstrap "
      "intervals are about ±0.05-0.10 and are given in docs/full2024/s7s_full_year.txt of the code archive (Charaschimpleekul &amp; Lu, 2026).", cap)]
s += [table([["Difference in slope", "Value", "Float", "Eddy-week", "Week", "Leave-month-out", "Verdict"],
             ["XiHe - persistence, cyclones, point", "-0.13", "<0.01", "<0.01", "<0.01", "-0.15 to -0.11", "robust"],
             ["XiHe - GLO12, cyclones, point*", "-0.13", "<0.01", "<0.01", "<0.01", "-", "robust"],
             ["XiHe - persistence, cyclones, displ.-corr.", "-0.17", "0.04", "<0.01", "<0.01", "-0.24 to -0.14", "robust"],
             ["WenHai - persistence, anticyclones 7-9 d, point", "+0.11", "<0.01", "<0.01", "0.01", "+0.08 to +0.13", "robust"],
             ["WenHai - persistence, anticyclones 7-9 d, displ.-corr.", "+0.09", "0.04", "0.08", "0.04", "+0.06 to +0.11", "borderline"],
             ["GLONET - persistence, cyclones, point", "-0.08", "0.05", "<0.01", "0.01", "-0.10 to -0.07", "borderline"],
             ["any AI - GLO12, anticyclones*", "≤ 0.03", "1.00", "≥ 0.9", "≥ 0.9", "-", "no difference"]],
            [54 * mm, 13 * mm, 13 * mm, 20 * mm, 13 * mm, 26 * mm, 21 * mm]),
      P("<b>Table S2.</b> Slope differences with Holm-adjusted p-values for three bootstrap resampling units and the range "
        "over the twelve leave-one-month-out estimates. * = unpaired comparison.", cap)]
s += [table([["R<super>2</super> minus persistence", "Anticyclones", "Cyclones", "All eddies"],
           ["GLO12*", "+0.01 [-0.12, +0.09]", "-0.05 [-0.16, +0.03]", "-0.01 [-0.08, +0.05]"],
           ["WenHai", "<b>-0.12 [-0.18, -0.06]</b>", "-0.05 [-0.15, +0.02]", "-0.06 [-0.13, -0.01]"],
           ["XiHe", "<b>-0.23 [-0.30, -0.15]</b>", "<b>-0.14 [-0.31, -0.08]</b>", "<b>-0.11 [-0.23, -0.05]</b>"],
           ["GLONET", "<b>-0.22 [-0.31, -0.13]</b>", "<b>-0.28 [-0.35, -0.22]</b>", "<b>-0.20 [-0.28, -0.16]</b>"],
           ["LangYa", "-0.05 [-0.10, 0.00]", "-0.07 [-0.12, -0.02]", "-0.05 [-0.08, 0.00]"]],
          [36 * mm, 42 * mm, 42 * mm, 42 * mm]),
    P("<b>Table S3.</b> Share of subsurface error variance explained by surface error (R<super>2</super>), each system minus "
      "persistence on the same pairs (GLO12 unpaired, *), with 95% float-bootstrap intervals. Bold: Holm-adjusted "
      "p &lt; 0.01 with floats as resampling unit. Persistence R<super>2</super> = 0.47 (anticyclones), 0.59 (cyclones), 0.56 (all).", cap)]
s += [table([["System", "KE unexplained<br/>day 1 / day 7", "KE drift<br/>minus GLO12 (points)", "KE amplitude ratio<br/>minus GLO12, day 1",
            "GS unexplained<br/>day 1 / day 7", "GS drift<br/>minus GLO12 (points)"],
           ["GLO12", "13% / 13%", "-", "-", "39% / 38%", "-"],
           ["WenHai", "13% / 13%", "+0.3 [+0.1, +0.6]", "+0.001 [0.000, +0.001]", "39% / 39%", "+0.5 [0.0, +1.0]"],
           ["XiHe", "13% / 20%", "<b>+7.0 [+5.9, +8.0]</b>", "<b>+0.053 [+0.045, +0.061]</b>", "31% / 40%", "<b>+10.3 [+8.9, +11.7]</b>"],
           ["GLONET", "15% / 25%", "<b>+10.1 [+9.1, +11.2]</b>", "-0.001 [-0.006, +0.005]", "43% / 58%", "<b>+15.6 [+14.4, +17.1]</b>"],
           ["LangYa", "13% / 13%", "-0.1 [-0.3, +0.2]", "-0.005 [-0.007, -0.003]", "41% / 40%", "+0.4 [-0.6, +1.5]"]],
          [20 * mm, 27 * mm, 31 * mm, 33 * mm, 27 * mm, 31 * mm]),
    P("<b>Table S4.</b> Steric consistency of each forecast with itself (Section 2.5), Kuroshio Extension (KE) and Gulf "
      "Stream (GS), 13 runs. Unexplained: share of eddy-scale sea level variance not explained by the steric height of "
      "the forecast's own 0-541 m column. Drift: change of that share from day 1 to day 7 (LangYa day 6) minus GLO12's "
      "change. Amplitude ratio: SD(steric height)/SD(sea level). 95% bootstrap intervals over runs; bold: interval "
      "excludes zero and the difference exceeds 0.01 or 1 point.", cap)]
s += [fig("fig6_example_cyclone.png", 165, "<b>Figure S1.</b> Example: zonal temperature sections through an observed "
          "cyclone at 159.2°E, 33.5°N on 18 September 2024 (dashed lines: DUACS radius), with the Argo profiles of seven "
          "floats within ±2 days (left; any latitude inside the eddy) and each forecast at 7-8 day lead. The case was "
          "chosen as the cyclone with the most floats, not for its forecast quality.")]
s += [fig("fig_salinity.png", 150, "<b>Figure S2.</b> Full-year salinity verification against Argo, 100-400 m, all "
          "leads, point sampling: (a) strength (regression slope through the origin of forecast on observed salinity "
          "anomaly; 1 = the full observed anomaly) and (b) profile RMSE, for anticyclones (red) and cyclones (blue), with "
          "95% float-bootstrap intervals.")]

out = os.path.join(HERE, "Manuscript_Subsurface_Eddies_2024.pdf")
doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=18 * mm,
                        title="Subsurface structure of mesoscale eddies in AI and physics-based ocean forecasts (draft)")
doc.build(s, onFirstPage=footer, onLaterPages=footer)
print(out)
