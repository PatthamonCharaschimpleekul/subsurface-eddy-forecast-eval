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
s += [P("Subsurface Structure of Mesoscale Eddies in AI and Physics-Based Ocean Forecasts: "
        "An Argo Composite Evaluation in the Kuroshio Extension", title),
      P("[Author names]", cen), P("<i>[Affiliations]</i>", cen),
      P("Corresponding author: [name, e-mail]", cen), Spacer(1, 4),
      P("Target journal: Geophysical Research Letters or JGR: Oceans. Draft of 29 November 2026; one year (2024), "
        "temperature, salinity and potential density verified against Argo. Replication years are planned.", note), Spacer(1, 6)]

s += [P("Key Points", h1),
      B("Argo composites of 1,841 in-eddy profiles show that forecasts keep 85-92% of the subsurface eddy anomaly; "
        "XiHe cyclones lose a quarter of their heat content"),
      B("XiHe and GLONET drift out of hydrostatic consistency: by day 7, 20-25% of their eddy-scale sea level is not "
        "explained by their own temperature and salinity, against 13% in GLO12; the drift recurs in the Gulf Stream"),
      B("Ranked by surface scores, three of four AI systems beat the physics-based GLO12; below the surface only WenHai "
        "does, and rankings within eddy types diverge")]

s += [P("Abstract", h1), P(
    "AI ocean forecast systems now score better than numerical systems on sea-level eddy metrics, but forecast eddies "
    "have been verified only at the surface. We evaluate the subsurface temperature, salinity and potential density of "
    "mesoscale eddies in one physics-based system (GLO12) and four AI systems (WenHai, XiHe, GLONET, LangYa) over 1-9 "
    "day leads, using 52 weekly runs from 2024 in the Kuroshio Extension and 1,841 Argo profiles inside "
    "satellite-detected eddies as composite truth. Forecasts keep 85-92% of the observed 100-400 m anomaly, except "
    "XiHe and GLONET cyclones (74-81%), and none makes eddies shallower. XiHe and GLONET also carry 0.06-0.08 °C of "
    "subsurface error that their surface error does not explain. A steric test on the forecasts' own fields shows "
    "why: by day 7, 20-25% of their eddy-scale sea level is not explained by their own temperature and salinity, "
    "against 13% in GLO12, WenHai and LangYa; the drift recurs in the Gulf Stream and is not a grid-resolution effect. "
    "Lower profile RMSE does not mean a better interior: XiHe has among the lowest RMSE at 7-9 days but the weakest "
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
    "surface, or on a standard error score, does not tell whether it gets the eddy right underneath.")]

s += [P("1 Introduction", h1), P(
    "Mesoscale eddies dominate ocean variability at scales of 50-200 km and carry most of their heat and salt anomaly "
    "around the thermocline, well below the surface (Chelton et al., 2011; Chaigneau et al., 2011; Zhang et al., 2013). "
    "This subsurface structure sets the thermocline depth and sound-speed structure that underwater acoustics depend on, "
    "controls how much heat eddies store and carry, and hosts subsurface marine heatwaves. (The mixed layer above about "
    "100 m is shown in the full-column composites but is not the focus of the measures, which use 100-400 m.) Short-range ocean forecasts are now produced both by data-assimilating numerical "
    "systems and by AI systems trained on reanalyses (Wang et al., 2024; Cui et al., 2025; El Aouni et al., 2025; "
    "Zhang et al., 2026). Recent AI systems report higher eddy detection rates than numerical systems in forecast sea "
    "level (Zhang et al., 2026), and AI forecasts are known to be smoother than reanalysis, with reduced eddy kinetic "
    "energy in some systems (Cui et al., 2025)."),
    P("Eddy verification of forecasts has so far used sea level only: detection rates and position, radius and "
      "amplitude errors of eddies found in forecast and observed sea surface height. Profile-based (Class-4) "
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
      "losses favour smooth fields, or they could match the physics-based system because they are trained on "
      "eddy-resolving reanalyses. The evaluation has two steps: we first assess the forecasts from sea level alone, as "
      "eddy verification usually does, then below the surface with Argo, and ask whether the two lead to the same "
      "conclusion.")]

s += [P("2 Data and Methods", h1), P("2.1 Forecasts", h2), P(
    "Forecasts come from the OceanBench archive (Mercator Ocean), which holds weekly runs started each Wednesday from "
    "GLO12 nowcasts and forced by operational atmospheric forecasts (Table 1). We use all 52 runs of 2024 for GLO12, "
    "WenHai, XiHe, GLONET and LangYa. The AI runs start from the GLO12 nowcast of the day before the run date, whereas "
    "the GLO12 file starts one day later with its own analysis. The AI systems were trained on the GLORYS12 reanalysis "
    "for periods ending before 2024: XiHe on 1993-2020 (Wang et al., 2024), LangYa on 1993-2019 (Yang et al., 2026), "
    "GLONET on 1993-2017 or 1993-2020 (El Aouni et al., 2025; the two versions in its documentation differ) and "
    "WenHai on 1993-2018 (Cui et al., 2025). The 2024 evaluation is therefore out of sample for all four AI systems. To compare systems at the same information age, every "
    "system is scored at lead = valid date minus its own initial date (1-9 days; 1-7 for LangYa). The persistence "
    "forecast holds the AI initial state (the GLO12 nowcast of the day before the run date) fixed, so it shares the AI "
    "lead definition. Lead 0 is never scored because the initial state already contains the Argo data."),
    table([["System", "Type", "Grid", "Levels in 0-541 m / 100-400 m", "Leads scored"],
           ["GLO12", "NEMO with data assimilation", "1/12°", "32 / 8", "1-9 d"],
           ["WenHai", "AI (Cui et al., 2025)", "1/12°", "22 / 8", "1-9 d"],
           ["XiHe", "AI (Wang et al., 2024)", "1/12°", "22 / 8", "1-9 d"],
           ["GLONET", "AI (El Aouni et al., 2025)", "1/4°", "9 / 4", "1-9 d"],
           ["LangYa", "AI (Yang et al., 2026)", "1/12°", "32 / 8", "1-7 d"],
           ["Persistence", "GLO12 nowcast held fixed", "1/12°", "32 / 8", "1-9 d"]],
          [24 * mm, 52 * mm, 16 * mm, 38 * mm, 22 * mm]),
    P("<b>Table 1.</b> Forecast systems. All AI systems start from GLO12 nowcasts. Strength and accuracy measures use "
      "100-400 m, which contains both observed eddy cores (220 m and 350 m); the full-column composites use 0-541 m "
      "(Section 3.2), and the steric test (Section 2.7) uses 13 of the 52 runs.", cap)]

s += [P("2.2 Observations and eddy detection", h2), P(
    "Eddies are detected daily in DUACS absolute dynamic topography (CMEMS multi-year L4 product; Taburet et al., "
    "2019) with py-eddy-tracker 3.6.1 (Mason et al., 2014), following the AVISO META practice (Pegliasco et al., "
    "2022): fields are averaged to 1/4°, high-pass filtered with a 700 km Bessel filter, and closed contours are "
    "searched every 0.002 m. The same detector is applied to forecast sea surface height, so observed and forecast "
    "eddies are found the same way. The observed maps contain a median 172 eddies (71 with radius ≥ 50 km and "
    "amplitude ≥ 5 cm, the eddies used here)."),
    P("Argo profiles (Argo, 2000) were taken from the Ifremer ERDDAP server with adjusted values in delayed or "
      "adjusted mode, quality flags 1-2 and good position and time, converted to potential temperature with TEOS-10 "
      "(McDougall & Barker, 2011) and interpolated to 10 m levels. Of 6,074 profiles in 25-45°N, 130-170°E during 2024, "
      "749 fall inside strong anticyclones and 1,092 inside strong cyclones (Figure 1); in-eddy profiles come from "
      "115 floats. Each profile is assigned to the largest observed eddy contour that contains it.")]

s += [fig("fig1_map.png", 150, "<b>Figure 1.</b> Study region with 2024 mean DUACS absolute dynamic topography "
          "(contours every 0.1 m) and the Argo profiles used, coloured by the observed eddy that contains them.")]

s += [P("2.3 Anomalies and sampling", h2), P(
    "Observed and forecast temperatures are expressed as anomalies from the same reference: the WOA23 monthly 0.25° "
    "climatology (Locarnini et al., 2024) plus a local background, the median anomaly of outside-eddy Argo profiles "
    "within 5° and 15 days. The background removes the large-scale 2024 warm anomaly, which otherwise makes cyclones "
    "appear warm. A Roemmich-Gilson monthly Argo field (Roemmich & Gilson, 2009) was tested as background and "
    "rejected because in this region it retains about half of each eddy's own anomaly; it is kept as a sensitivity. "
    "Forecasts are interpolated to each profile's position, valid day and depths. Because a small position error "
    "otherwise counts twice (the double penalty; Crocker et al., 2020), we also sample each forecast at the same "
    "relative position inside the matched forecast eddy (displacement-corrected sampling): the forecast eddy of the "
    "same polarity whose centre lies inside the observed eddy, with the offset scaled by the radius ratio (clipped to "
    "0.5-2; Figure 2a). Figure 2b shows the anomaly definition and the depth layers used."),
    P("Salinity and potential density are treated the same way on the full-column extraction (0-541 m, all 52 runs). "
      "The salinity reference is the local outside-eddy Argo background alone. Potential density sigma-0 is computed with TEOS-10 from potential temperature and practical salinity, for "
      "Argo and for each forecast, and its reference is likewise its local outside-eddy Argo background. Profiles are "
      "used from 10 to 500 m, the range of the stored Argo profiles; layer strengths are the regression slope through "
      "the origin of the forecast on the observed layer-mean anomaly for 10-100 m, 100-400 m and 400-500 m.")]
s += [fig("fig_schematic.png", 160, "<b>Figure 2.</b> Method. (a) Plan view: an Argo profile inside an observed "
          "eddy (DUACS contour) and the matched forecast eddy of the same sign whose centre lies within the observed "
          "radius. Point sampling takes the forecast at the Argo position (square); displacement-corrected sampling takes "
          "it at the same relative position inside the forecast eddy, with the offset scaled by the radius ratio "
          "(diamond). (b) Section through an anticyclone: sea level, isotherms, the Argo column (10-500 m), the forecast "
          "column (0-541 m) and the layers used; anomalies are relative to WOA23 plus the local outside-eddy Argo "
          "background (temperature) or to the background alone (salinity, potential density). Schematic, not to scale.")]

s += [P("2.4 Subsurface measures and statistics", h2), P(
    "The primary measure of eddy strength is the regression slope through the origin of forecast on observed "
    "100-400 m mean anomaly across all profiles of one eddy type and lead group; 1 means the forecast keeps the full "
    "observed anomaly. A ratio at the observed core depth, planned originally, was found to be biased low by small "
    "core-depth offsets and is reported only as a secondary measure. Vertical structure is summarised by the "
    "anomaly-weighted mean depth of the composite over 100-400 m. Accuracy is measured by profile RMSE over 100-400 m, "
    "by the CRPS (Hersbach, 2000) of the 100-400 m mean temperature with a 13-point neighbourhood within 25 km (HiRA; "
    "Mittermaier, 2014), and by the win rate, the share of profiles at which a system is closer to Argo than "
    "persistence. Confidence intervals are 95% block-bootstrap intervals with floats as blocks (1,000 resamples). "
    "AI systems and persistence share profile-lead pairs and are compared paired; GLO12 never shares a pair with them "
    "at equal information age and is compared unpaired. P-values are Holm-corrected within each comparison family "
    "(Holm, 1979). A difference is called robust only if it holds with floats, observed eddy-weeks and calendar weeks "
    "as resampling units, and keeps its sign when any one month is left out."),
    P("2.5 Sea level and subsurface coupling", h2), P("To relate surface and interior, we compute at every in-eddy profile the local sea surface height anomaly "
      "eta' (the field minus a Gaussian large-scale part with sigma = 130 km, half-power wavelength about 700 km like "
      "the eddy filter) and the 100-400 m mean temperature anomaly T'. The observed pair uses DUACS and Argo; each "
      "forecast pair uses the forecast's own sea surface height and temperature at the same place and valid day. The "
      "coupling coefficient dT'/deta' is the regression slope of T' on eta'. To test whether a forecast's subsurface "
      "error follows from its surface error, we regress the subsurface error (T'f - T'o) on the surface error "
      "(eta'f - eta'o) and report the explained variance R2. The heat content anomaly of the layer is "
      "Q' = rho cp times the depth integral of T' over 100-400 m (rho cp = 4.09 x 10<super>6</super> J m<super>-3</super> K<super>-1</super>), "
      "given in kJ/cm<super>2</super>."),
    P("2.6 Surface eddy scores", h2), P("To reproduce the usual surface-only evaluation we use five sea-level "
      "scores, all against DUACS, similar to the detection and amplitude scores of published eddy verification of "
      "forecasts (e.g. Zhang et al., 2026). (1) The surface strength: the regression slope through the origin of the "
      "forecast's eddy-scale sea level anomaly eta' (Section 2.5) on the observed one at the in-eddy profiles, computed like "
      "the subsurface strength. (2) The root-mean-square error of eta' at these profiles. (3) The share of observed "
      "eddies matched by a forecast eddy of the same polarity whose centre lies inside the observed eddy (Section 2.3). "
      "(4) The surface amplitude ratio of matched eddies: the summed detector amplitude (extremum minus outermost "
      "closed contour) of the forecast eddies over that of the observed eddies. (5) The mean distance between forecast "
      "and observed centres of matched eddies. Scores (2)-(5) are computed on the identical pairs of Section 2.8."),
    P("2.7 Steric consistency test", h2), P("A steric test checks each forecast against itself, without observations. For 13 runs (every fourth "
      "week of 2024) and two valid days per run (day 1 and day 7; day 6 for LangYa), we computed from each forecast's own "
      "potential temperature and salinity the steric height of the 0-541 m column (the specific volume anomaly "
      "integrated over pressure with TEOS-10, divided by g; all systems have a level at 541 m, so all are truncated "
      "alike), and its thermosteric and halosteric parts (salinity or temperature held at the box-mean profile). "
      "Steric height and the forecast's sea surface height were averaged to 1/4° and high-passed with the same filter "
      "as eta', so no climatology is needed and the two sides are treated identically. Over all ocean points that "
      "reach 541 m we report the share of sea level variance not explained by the steric height (1 - r<super>2</super>) and "
      "the regression slope of steric height on sea level, and compare each AI system with GLO12 on the same runs "
      "(bootstrap over runs). Sea level not explained by the upper 541 m includes deeper steric and barotropic "
      "contributions, so the absolute values matter less than the difference from GLO12. Because this test needs no "
      "observations, we repeated it for the same 13 runs in a Gulf Stream box of the same size (25-45°N, 80-40°W). As "
      "the slope b equals r times the amplitude ratio SD(h')/SD(eta'), we also report the amplitude ratio, and the "
      "change of the unexplained share from day 1 to day 7 relative to GLO12's change."),
    P("2.8 Surface versus subsurface ranking", h2), P("To ask whether surface and subsurface evaluations lead to the same conclusion, we rank the five systems twice on "
      "identical pairs: in-eddy profiles whose profile, run and valid day exist for every system and for persistence, "
      "within the first seven days of the AI runs (so that LangYa is included). Because AI lead 1 falls on GLO12's "
      "unscored lead 0, the AI systems enter at leads 2-7 and GLO12 at leads 1-6, one day fresher. Two checks remove "
      "this and the LangYa constraint: each system at its own leads 1-7 (equal information age; the profile sets then "
      "differ slightly), and the four systems without LangYa at leads 1-9 (GLO12 1-8, because persistence has no "
      "lead 10). The surface view uses four common eddy scores against "
      "DUACS: the root-mean-square error of eddy-scale sea level eta' at the profile, the share of observed eddies "
      "matched by a forecast eddy, the departure of the surface amplitude ratio from 1, and the distance between "
      "forecast and observed centres. The subsurface view uses four Argo scores: the departure of the strength from 1, "
      "the departure of the 100-400 m heat content ratio from 1, the 100-400 m profile RMSE and the win rate against "
      "persistence. Each system is ranked on each score and the four ranks of a view are averaged. Scores, ranking and "
      "decision rule were fixed before computing: the views differ if they name different best systems or if the 95% "
      "interval of Kendall's tau between the two mean-rank orders includes zero (1,000 float bootstrap resamples). "
      "Rankings are made per eddy type and for all eddies, with each score averaged over the two types."),
    P("2.9 Method checks", h2), P("Two checks bound the method error. At lead 0 the GLO12 initial state matches 87% of observed eddies with a "
      "median centre error of 27 km (persistence 93%, 18 km), which sets the floor of position error from the "
      "detection itself. A synthetic forecast equal to the observed anomaly plus 0.5 °C noise returns a slope of "
      "1.00, so the measure is unbiased by noise.")]

s += [P("3 Results", h1), P("3.1 A surface-only evaluation favours most AI systems", h2), P(
    "Judged from sea level alone, as eddy forecasts are usually verified, three of the four AI systems look as good as "
    "or better than the physics-based GLO12, and only XiHe is clearly worse (Table 2; Figure 3, left column). GLO12, "
    "WenHai, GLONET and LangYa keep 0.86-0.88 of the anticyclone and 0.89-0.92 of the cyclone sea-level signal, as "
    "much as persistence, and match 71-84% of the observed anticyclones and 84-93% of the cyclones. WenHai and GLONET "
    "have a smaller sea-level error than GLO12 for both eddy types."),
    P("XiHe keeps only 0.77 and 0.71 of the sea-level signal, matches 58% and 73% of the eddies and keeps 56% and 66% of "
      "their surface amplitude. The following sections test this surface verdict below the surface."),
    table([["System", "eta' strength<br/>AC / C", "eta' RMSE (cm)<br/>AC / C", "Eddies matched<br/>AC / C",
            "Amplitude ratio<br/>AC / C", "Centre distance (km)<br/>AC / C"],
           ["GLO12", "0.87 / 0.91", "8.2 / 7.8", "81% / 92%", "0.82 / 0.93", "35 / 28"],
           ["WenHai", "0.88 / 0.91", "7.7 / 7.1", "82% / 92%", "0.83 / 0.90", "32 / 25"],
           ["XiHe", "0.77 / 0.71", "9.6 / 10.0", "58% / 73%", "0.56 / 0.66", "37 / 25"],
           ["GLONET", "0.86 / 0.89", "7.5 / 7.4", "71% / 84%", "0.78 / 0.92", "35 / 25"],
           ["LangYa", "0.88 / 0.92", "8.4 / 6.8", "84% / 93%", "0.85 / 0.92", "33 / 27"],
           ["Persistence", "0.87 / 0.92", "-", "-", "-", "-"]],
          [22 * mm, 27 * mm, 29 * mm, 29 * mm, 29 * mm, 34 * mm]),
    P("<b>Table 2.</b> Surface eddy scores against DUACS (AC = anticyclones, C = cyclones). eta' strength: regression "
      "slope through the origin of forecast on observed eddy-scale sea level at the in-eddy profiles, all leads. The "
      "other scores use the identical pairs of the ranking test (Section 2.8; AI leads 2-7, GLO12 1-6): root-mean-square "
      "error of eta', share of observed eddies matched by a forecast eddy, ratio of summed forecast to summed observed "
      "detector amplitude of matched eddies, and mean centre distance of matched eddies.", cap)]
s += [fig("fig3_strength.png", 150, "<b>Figure 3.</b> Strength of the eddy signal at the surface (left: eddy-scale sea "
          "level eta' against DUACS) and below it (right: 100-400 m mean temperature anomaly against Argo), on the same "
          "in-eddy profiles with point sampling, by lead group and over all leads; persistence in the bottom row. "
          "Strength is the regression slope through the origin of forecast on observed anomaly (1 = the full observed "
          "anomaly). LangYa's 7-9 day group contains lead 7 only.")]

s += [P("3.2 Below the surface, XiHe and GLONET cyclones are the weakest", h2), P(
    "Below the surface the forecasts keep 85-92% of the observed 100-400 m temperature anomaly, but XiHe cyclones keep "
    "only 74-75% and GLONET cyclones 79-81% (Figure 3, right column). Salinity and potential density show the "
    "same two deficits (Figure 4, Table 3). The two columns of Figure 3 thus differ: GLONET keeps 0.89 of the cyclone "
    "sea-level signal but 0.79 of the interior, whereas XiHe keeps 0.77 of the anticyclone sea-level signal but 0.87 "
    "of the interior."),
    P("The observed composites define the target (Figure 4). The anticyclone is 2.2 °C warmer than its surroundings "
      "over 100-400 m, with its core at 220 m; the cyclone is 2.3 °C colder, with its core at 350 m. Salinity follows "
      "temperature (+0.08 and -0.18 psu), with its extremum above the temperature extremum (160 m and 300 m), and "
      "potential density has the opposite sign (-0.26 and +0.36 kg/m3), so temperature controls the density anomaly. "
      "This agrees with the 1999-2013 Argo composite of Sun et al. (2017) for the same region, except that their "
      "anticyclone core is deeper (about 410 m), possibly because they used longer-lived eddies detected from "
      "geostrophic velocity and a wider background. All forecast composites have the observed shape and sign but a "
      "smaller amplitude.")]
s += [fig("fig2_composites.png", 160, "<b>Figure 4.</b> Full-year composite anomaly profiles from 10 to 500 m of "
          "temperature (left), salinity (middle) and potential density sigma-0 (right) inside anticyclones (top) and "
          "cyclones (bottom), for Argo (black) and each forecast at the same in-eddy profiles (all 52 runs, all leads, "
          "point sampling; about 900 anticyclone and 1,300 cyclone pairs per system); persistence dashed. Shading: "
          "near-surface layer (0-100 m, blue) and the 100-400 m layer of the strength measures (grey); thin grey lines: 95% "
          "float-bootstrap interval of the Argo mean (dotted), wide because a few floats in long-lived eddies contribute many "
          "profiles (forecast-minus-Argo comparisons use the same profiles and are much narrower; Table 4). GLONET has "
          "only three levels above 100 m (0.5, 47 and 92 m), so its near-surface profiles are coarse. Displacement-corrected "
          "values are given in Table 4.")]
s += [table([['Variable', 'System', 'AC 10-100', 'AC 100-400', 'AC 400-500', 'C 10-100', 'C 100-400', 'C 400-500'], ['T', 'GLO12', '0.85', '0.88', '0.86', '0.64', '0.87', '0.91'], ['', 'WenHai', '0.88', '0.90', '0.86', '0.67', '0.85', '0.90'], ['', 'XiHe', '0.80', '0.87', '0.88', '0.67', '0.74', '0.81'], ['', 'GLONET', '0.81', '0.87', '0.86', '0.76', '0.79', '0.85'], ['', 'LangYa', '0.89', '0.88', '0.85', '0.70', '0.88', '0.92'], ['', 'Persistence', '0.85', '0.87', '0.84', '0.72', '0.87', '0.91'], ['S', 'GLO12', '0.79', '0.83', '0.79', '0.85', '0.89', '0.92'], ['', 'WenHai', '0.81', '0.85', '0.82', '0.85', '0.89', '0.90'], ['', 'XiHe', '0.81', '0.86', '0.84', '0.75', '0.83', '0.89'], ['', 'GLONET', '0.82', '0.83', '0.68', '0.70', '0.82', '0.88'], ['', 'LangYa', '0.83', '0.84', '0.78', '0.87', '0.90', '0.90'], ['', 'Persistence', '0.79', '0.81', '0.76', '0.87', '0.90', '0.90'], ['sigma-0', 'GLO12', '0.86', '0.88', '0.86', '0.72', '0.90', '0.95'], ['', 'WenHai', '0.89', '0.90', '0.85', '0.73', '0.88', '0.94'], ['', 'XiHe', '0.80', '0.86', '0.84', '0.66', '0.79', '0.85'], ['', 'GLONET', '0.79', '0.83', '0.85', '0.72', '0.85', '0.91'], ['', 'LangYa', '0.91', '0.86', '0.84', '0.73', '0.90', '0.96'], ['', 'Persistence', '0.87', '0.87', '0.83', '0.76', '0.90', '0.95']], [20 * mm, 22 * mm] + [21 * mm] * 6),
    P("<b>Table 3.</b> Strength of each layer: regression slope through the origin of the forecast on the observed "
      "layer-mean anomaly (AC = anticyclones, C = cyclones), full year, all leads, point sampling. 95% float-bootstrap "
      "intervals are about +/-0.05-0.10 and are listed in the project results file.", cap)]

s += [P("The XiHe cyclone deficit is the only robust difference between systems (Table 5). XiHe cyclones are 0.13 "
        "weaker than both GLO12 and persistence for every resampling unit and with any month left out (an example "
        "section is shown in Figure S1). The deficit remains with displacement-corrected sampling (0.75), which uses only "
        "the eddies XiHe keeps, so even those have lost a quarter of their anomaly. XiHe also misses eddies: it matches "
        "65% of the observed in-eddy profiles with a forecast eddy, against 78-89% for the other systems (Table 4)."),
      P("No AI system differs from GLO12 in anticyclone strength. WenHai keeps anticyclones better than persistence at "
        "7-9 days (+0.11), because persistence decays as the real eddy moves away. The GLONET cyclone deficit relative "
        "to persistence (-0.08) is borderline."),
    table([["", "Anticyclones point", "Anticyclones displ.-corr.", "Cyclones point", "Cyclones displ.-corr.", "Eddy matched"],
           ["GLO12", "0.88 [0.77, 0.95]", "0.91 [0.81, 0.95]", "0.87 [0.78, 0.89]", "0.90 [0.79, 0.94]", "87%"],
           ["WenHai", "0.90 [0.83, 0.94]", "0.92 [0.86, 0.95]", "0.85 [0.78, 0.86]", "0.88 [0.81, 0.91]", "87%"],
           ["XiHe", "0.87 [0.75, 0.94]", "0.92 [0.85, 0.97]", "<b>0.74 [0.71, 0.81]</b>", "<b>0.75 [0.73, 0.81]</b>", "65%"],
           ["GLONET", "0.87 [0.79, 0.91]", "0.88 [0.83, 0.92]", "0.79 [0.76, 0.86]", "0.81 [0.78, 0.88]", "78%"],
           ["LangYa", "0.88 [0.81, 0.91]", "0.89 [0.83, 0.92]", "0.88 [0.84, 0.90]", "0.88 [0.80, 0.91]", "89%"],
           ["Persistence", "0.87 [0.80, 0.92]", "0.90 [0.84, 0.94]", "0.87 [0.83, 0.89]", "0.92 [0.80, 0.96]", "89%"]],
          [21 * mm, 30 * mm, 32 * mm, 30 * mm, 32 * mm, 20 * mm]),
    P("<b>Table 4.</b> Subsurface strength (regression slope of forecast on observed 100-400 m anomaly, all leads) with "
      "95% float-bootstrap intervals. 1 = observed strength. n = 741-952 pairs for anticyclones and 1,073-1,378 for "
      "cyclones (point sampling). Eddy matched: share of in-eddy profiles (all leads 1-9, both eddy types) "
      "whose observed eddy has a matched forecast eddy; Table 2 instead counts eddies, per eddy type, on the ranking pairs.", cap),
      table([["Difference in slope", "Value", "Float", "Eddy-week", "Week", "Leave-month-out", "Verdict"],
             ["XiHe - persistence, cyclones, point", "-0.13", "<0.01", "<0.01", "<0.01", "-0.15 to -0.11", "robust"],
             ["XiHe - GLO12, cyclones, point*", "-0.13", "<0.01", "<0.01", "<0.01", "-", "robust"],
             ["XiHe - persistence, cyclones, displ.-corr.", "-0.17", "0.04", "<0.01", "<0.01", "-0.24 to -0.14", "robust"],
             ["WenHai - persistence, anticyclones 7-9 d, point", "+0.11", "<0.01", "<0.01", "0.01", "+0.08 to +0.13", "robust"],
             ["WenHai - persistence, anticyclones 7-9 d, displ.-corr.", "+0.09", "0.04", "0.08", "0.04", "+0.06 to +0.11", "borderline"],
             ["GLONET - persistence, cyclones, point", "-0.08", "0.05", "<0.01", "0.01", "-0.10 to -0.07", "borderline"],
             ["any AI - GLO12, anticyclones*", "≤ 0.03", "1.00", "≥ 0.9", "≥ 0.9", "-", "no difference"]],
            [54 * mm, 13 * mm, 13 * mm, 20 * mm, 13 * mm, 26 * mm, 21 * mm]),
      P("<b>Table 5.</b> Slope differences with Holm-adjusted p-values for three bootstrap resampling units and the range "
        "over the twelve leave-one-month-out estimates. * = unpaired comparison.", cap)]

s += [P("The layers do not rank the systems the same way (Table 3). Near the surface (10-100 m) every system keeps "
        "less of the cyclone anomaly (0.64-0.76) than below it, and there GLONET keeps the most, although it has only "
        "three levels above 100 m. At 400-500 m XiHe and GLONET cyclones remain the weakest. In density, XiHe and "
        "GLONET cyclones keep 0.79 and 0.85 at 100-400 m against 0.88-0.90 for the other systems. All statistics use "
        "100-400 m because this layer holds both observed cores and avoids the seasonal mixed layer; the cyclone "
        "anomaly is still about -2.0 °C at 500 m, so its deepest part lies below the deepest AI levels (541-644 m)."),
      P("The forecasts place the anomaly at the right depth and lose heat in proportion to strength. The "
        "anomaly-weighted mean depth over 100-400 m differs from Argo by at most 2 m in anticyclones and by 1.5-7 m "
        "(deeper) in cyclones for every system, persistence included, less than the 10 m level spacing; no forecast "
        "makes eddies shallower. The observed eddies carry +269 and -286 kJ/cm<super>2</super> over 100-400 m; the "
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
    "Point-wise accuracy scores favour the AI systems, but not the ones with the best eddy interior. From day 5 onward "
    "the AI systems have lower 100-400 m profile RMSE (1.00-1.31 °C) than GLO12 (1.23-1.44 °C), in line with published "
    "bulk scores, yet XiHe, with among the lowest RMSE at 7-9 days, has the weakest cyclones. Biases are within "
    "±0.13 °C."),
    P("Against persistence only WenHai stands out (Figure 5). Inside anticyclones it is closer to Argo than "
      "persistence in 57% of cases at 7-9 days and has a lower CRPS (-0.17 °C), whereas GLONET loses to persistence in "
      "58-59% of cases inside and outside eddies. Within six days no system beats persistence by much, because the "
      "subsurface anomaly changes slowly. Heat-content errors at single profiles (95-192 kJ/cm<super>2</super>) are as "
      "large as the eddy signal itself, so these forecasts can be judged on composites but not on single eddies.")]
s += [fig("fig5_win_rate.png", 155, "<b>Figure 5.</b> Win rate against persistence (share of profiles at which the "
          "system is closer to Argo over 100-400 m, same profile, run and valid day), by lead group and over all leads. "
          "Blue: beats persistence; red: loses to it; 50% = no better than persistence. Bold with * marks a 95% "
          "float-bootstrap interval that excludes 50%.")]

s += [P("3.4 Surface and subsurface evaluations reach different verdicts", h2), P(
    "A surface-only and a subsurface evaluation agree on the best and worst systems only when eddy types are pooled; "
    "within each eddy type they disagree, and they disagree on whether AI beats the physics-based system (Figures 6 "
    "and 7, Table 6)."),
    P("For matched eddies, surface amplitude does not predict subsurface strength (Figure 6). XiHe anticyclones keep "
      "only 41-54% of the observed detector amplitude yet 0.92-0.93 of their interior, as much as any system; GLONET "
      "cyclones keep a near-normal surface amplitude (0.90) but only 0.78-0.82 of their interior. Across systems and "
      "lead groups the two are correlated for cyclones (Spearman 0.75, p &lt; 0.01) but not for anticyclones (0.09, "
      "p = 0.74).")]
s += [fig("fig4_surface_subsurface.png", 145, "<b>Figure 6.</b> Surface amplitude ratio against subsurface strength "
          "(displacement-corrected) for matched eddies, one point per system over all leads, with 95% float-bootstrap "
          "intervals on both axes. Grey lines mark perfect agreement; the dotted line marks equal loss at the surface and "
          "below it. XiHe anticyclones lose half of their surface amplitude but keep their interior.")]
s += [P("Ranked on identical pairs by four surface and four subsurface scores (Section 2.8), the views agree over all "
        "eddies (Kendall tau +0.67 [+0.32, +1.00]): WenHai is best and XiHe worst in both (Figure 7). Within eddy "
        "types they separate. For anticyclones (tau 0.00) XiHe moves from last at the surface to second below it, "
        "and LangYa from second to last; for cyclones (tau +0.67) GLONET falls from joint second to fourth. By the "
        "rule fixed in advance the views therefore differ for each eddy type, and pooling hides opposite moves."),
      P("The views also disagree on the AI advance. At the surface three of the four AI systems rank above GLO12; "
        "below the surface only WenHai does consistently (at equal information age LangYa, whose fields barely evolve, "
        "also does). Both checks keep this verdict (Table 6). Which system is best is itself uncertain: the two views "
        "name the same best system in only 48-58% of resamples."),
    table([["System", "Anticyclones<br/>surface / subsurface", "Cyclones<br/>surface / subsurface", "All eddies<br/>surface / subsurface"],
           ["GLO12", "3.00 / 3.38", "3.00 / 2.50", "3.50 / 2.25"],
           ["WenHai", "1.75 / 1.25", "2.75 / 2.50", "1.75 / 1.75"],
           ["XiHe", "5.00 / 3.12", "4.50 / 4.75", "4.75 / 4.75"],
           ["GLONET", "3.25 / 3.50", "2.75 / 4.25", "3.25 / 4.00"],
           ["LangYa", "2.00 / 3.75", "2.00 / 1.00", "1.75 / 2.25"],
           ["Kendall tau [95% CI]", "0.00 [-0.32, +0.80]", "+0.67 [+0.00, +0.95]", "+0.67 [+0.32, +1.00]"],
           ["Same best system (resamples)", "58%", "54%", "48%"],
           ["Verdict (rule fixed in advance)", "differ", "differ", "agree"],
           ["Check: equal information age, tau", "+0.44 [-0.32, +0.89]", "+0.53 [+0.00, +1.00]", "+0.74 [+0.40, +1.00]"],
           ["Check: four systems, 1-9 d, tau", "+0.33 [+0.00, +1.00]", "+0.18 [+0.00, +1.00]", "+0.67 [+0.33, +1.00]"]],
          [46 * mm, 40 * mm, 40 * mm, 40 * mm]),
    P("<b>Table 6.</b> Mean rank (1 = best) of each system over four surface scores against DUACS and four subsurface "
      "scores against Argo, on identical in-eddy pairs within the first seven days of the AI runs (AI leads 2-7, "
      "GLO12 1-6). The last two rows repeat the test at equal information age and for four systems at 1-9 days.", cap)]
s += [fig("fig9_rank.png", 150, "<b>Figure 7.</b> Place of each system (1 = best of five; ties share a place) by "
          "surface scores against DUACS and by subsurface scores against Argo, for anticyclones, cyclones and all eddies, "
          "from the mean ranks in Table 6. Arrows mark a move of one place or more below the surface. Kendall's tau "
          "between the two orders with its 95% float-bootstrap interval is given above each panel.")]

s += [P("3.5 Mechanism: XiHe and GLONET decouple sea level from their interior", h2), P(
    "XiHe and GLONET carry subsurface errors that their surface errors do not show, and their sea level drifts away "
    "from the density of their own water column during the forecast. GLO12, WenHai and LangYa do neither (Figures 8 "
    "and 9, Tables 7 and 8)."),
    P("On average the forecasts keep the observed link between sea level and subsurface heat. Argo and DUACS give "
      "0.140 °C of 100-400 m anomaly per centimetre of sea level in anticyclones and 0.126 °C/cm in cyclones, and every "
      "forecast is within 0.011 °C/cm of these values, except GLONET cyclones (0.096 °C/cm, 24% less; Figure 8a)."),
    P("The errors, however, are linked less tightly. In persistence and GLO12 the surface error explains 47-59% of the "
      "subsurface error variance; in the AI systems this share is lower, by 0.05-0.06 for WenHai and LangYa and by "
      "0.11-0.20 for XiHe and GLONET (Table 7, Figure 8b)."),
    P("A lower share can also come from smaller total errors, so we compare the residual standard deviation, the part "
      "of the subsurface error unrelated to the surface error (Figure 8c). XiHe and GLONET carry 0.06-0.08 °C more of "
      "it than persistence (0.76 °C), already at 1-3 days; WenHai and LangYa do not (-0.05 and -0.01 °C), so their "
      "lower share reflects smaller errors. Real decoupling is therefore found only in XiHe and GLONET."),
    P("The two systems decouple in different ways. XiHe anticyclones carry 13% more heat per centimetre of their own "
      "sea level than observed (ratio 1.13 [1.07, 1.19]): their sea level is weakened more than their interior, which "
      "is why their detector amplitude is so low (Section 3.4). GLONET flattens the cold core of cyclones (0.80 of the "
      "observed anomaly in the core, r/R &lt; 0.5, against 0.97 at the rim) without flattening their sea level. Most "
      "of this core deficit is a grid effect: GLO12 averaged to GLONET's 1/4° grid and levels weakens from 0.87 to "
      "0.82, and GLONET's remaining deficit relative to it is not significant."),
    table([["R2 minus persistence", "Anticyclones", "Cyclones", "All eddies"],
           ["GLO12*", "+0.01 [-0.12, +0.09]", "-0.05 [-0.16, +0.03]", "-0.01 [-0.08, +0.05]"],
           ["WenHai", "<b>-0.12 [-0.18, -0.06]</b>", "-0.05 [-0.15, +0.02]", "-0.06 [-0.13, -0.01]"],
           ["XiHe", "<b>-0.23 [-0.30, -0.15]</b>", "<b>-0.14 [-0.31, -0.08]</b>", "<b>-0.11 [-0.23, -0.05]</b>"],
           ["GLONET", "<b>-0.22 [-0.31, -0.13]</b>", "<b>-0.28 [-0.35, -0.22]</b>", "<b>-0.20 [-0.28, -0.16]</b>"],
           ["LangYa", "-0.05 [-0.10, -0.00]", "-0.07 [-0.12, -0.02]", "-0.05 [-0.08, -0.00]"]],
          [36 * mm, 42 * mm, 42 * mm, 42 * mm]),
    P("<b>Table 7.</b> Share of subsurface error variance explained by surface error (R2), each system minus "
      "persistence on the same pairs (GLO12 unpaired, *), with 95% float-bootstrap intervals. Bold: Holm-adjusted "
      "p &lt; 0.01 with floats as resampling unit. Persistence R2 = 0.47 (anticyclones), 0.59 (cyclones), 0.56 (all).", cap)]
s += [fig("fig7_coupling.png", 150, "<b>Figure 8.</b> (a) Coupling coefficient dT'/deta' (regression with intercept, "
          "100-400 m) in each forecast (dots, 95% float-bootstrap intervals) and in Argo with DUACS at the same profiles "
          "(bars). (b) Share of the forecast's subsurface error variance explained by its surface error. (c) Residual "
          "standard deviation SD(dT') x (1 - R2)<super>1/2</super>, the subsurface error not related to the surface "
          "error (°C). All leads, point sampling; 95% float-bootstrap intervals.")]

s += [P("The steric test confirms the decoupling with the forecasts alone (Figure 9, Table 8). In GLO12, 13% of the "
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
        "10 points in XiHe and 16 points in GLONET from day 1 to day 7, and not in WenHai or LangYa (Table 8). GLO12 "
        "averaged to GLONET's grid does not drift in either region, so GLONET's drift is not a resolution effect."),
    table([["System", "KE unexplained<br/>day 1 / day 7", "KE drift<br/>minus GLO12 (points)", "KE amplitude ratio<br/>minus GLO12, day 1",
            "GS unexplained<br/>day 1 / day 7", "GS drift<br/>minus GLO12 (points)"],
           ["GLO12", "13% / 13%", "-", "-", "39% / 38%", "-"],
           ["WenHai", "13% / 13%", "+0.3 [+0.1, +0.6]", "+0.001 [0.000, +0.001]", "39% / 39%", "+0.5 [0.0, +1.0]"],
           ["XiHe", "13% / 20%", "<b>+7.0 [+5.9, +8.0]</b>", "<b>+0.053 [+0.045, +0.061]</b>", "31% / 40%", "<b>+10.3 [+8.9, +11.7]</b>"],
           ["GLONET", "15% / 25%", "<b>+10.1 [+9.1, +11.2]</b>", "-0.001 [-0.006, +0.005]", "43% / 58%", "<b>+15.6 [+14.4, +17.1]</b>"],
           ["LangYa", "13% / 13%", "-0.1 [-0.3, +0.2]", "-0.005 [-0.007, -0.003]", "41% / 40%", "+0.4 [-0.6, +1.5]"]],
          [20 * mm, 27 * mm, 31 * mm, 33 * mm, 27 * mm, 31 * mm]),
    P("<b>Table 8.</b> Steric consistency of each forecast with itself (Section 2.7), Kuroshio Extension (KE) and Gulf "
      "Stream (GS), 13 runs. Unexplained: share of eddy-scale sea level variance not explained by the steric height of "
      "the forecast's own 0-541 m column. Drift: change of that share from day 1 to day 7 (LangYa day 6) minus GLO12's "
      "change. Amplitude ratio: SD(steric height)/SD(sea level). 95% bootstrap intervals over runs; bold: interval "
      "excludes zero and the difference exceeds 0.01 or 1 point.", cap)]
s += [fig("fig8_steric.png", 150, "<b>Figure 9.</b> Steric consistency of each forecast with itself in the Kuroshio Extension (a, b) and the "
          "Gulf Stream (c, d): (a, c) share of eddy-scale sea level variance not explained by the steric height of its own "
          "0-541 m temperature and salinity, and (b, d) amplitude ratio SD(steric height)/SD(sea level), at day 1 (open) "
          "and day 7 (filled; LangYa day 6), joined by an arrow. Means over 13 runs with 95% bootstrap intervals over runs; paired "
          "differences from GLO12 are given in Table 8.")]

s += [P("4 Discussion", h1), P(
    "The main result is that forecast skill below the surface is not reliably predicted by the metrics in current use, and "
    "that this is a property of the AI systems rather than of forecasting in general. The AI systems have learned the "
    "mean relation between sea level and subsurface heat (Figure 8a), but XiHe and GLONET carry subsurface errors "
    "that are not tied to their surface errors, which GLO12 does not (Table 7 and the residual analysis). In a physics-based model, hydrostatic and geostrophic balance bind sea "
    "level to the density of the water column, so an error in the interior usually shows up at the surface; GLO12's "
    "errors are as coherent as those of persistence. An AI model has no such constraint: it can predict surface and "
    "interior fields that are each plausible but not mutually consistent at a given place and time. The steric test "
    "shows that this happens, and when: XiHe and GLONET leave hydrostatic consistency during the forecast, while "
    "WenHai keeps it as well as GLO12 does, which shows that the consistency can be learned. LangYa also keeps it, "
    "but its sea level and interior both stay close to the initial state (Section 3.5), consistent with sea surface "
    "height being an input rather than a forecast target in its description (Yang et al., 2026), so it does not show "
    "that consistency is maintained while the ocean evolves. GLONET's drift is not a resolution effect (GLO12-coarse does "
    "not drift), although its grid does explain most of its weaker cyclone interior."),
    P("None of the four published architectures imposes hydrostatic balance, and none of the main papers reports "
    "an ablation that tests consistency between sea level and the interior (XiHe and GLONET report no ablations; "
    "LangYa refers to ablations in its supplement, scored by field errors). The published designs nevertheless differ "
    "in a way that matches our results. WenHai forecasts the daily tendency, which is added to the current state, "
    "rolled out autoregressively and fine-tuned on 5-day sequences (Cui et al., 2025); small increments keep the "
    "balance of the initial analysis. XiHe predicts sea level and the 3D fields jointly but directly at each lead, "
    "without a rollout, and with a plain mean-squared-error loss (Wang et al., 2024); an offset present at day 1, "
    "before any error growth, fits this design. GLONET rolls out full states day by day at 1/4°, with Fourier neural "
    "operators for large scales and convolutional layers for small scales (El Aouni et al., 2025), which fits a mismatch "
    "that grows with lead. These are hypotheses: tendency versus full-state prediction, rollout length and grid "
    "resolution can be separated only by the developers' ablations, which we recommend should include a steric "
    "consistency score such as ours."),
    P("Without such a constraint a system can "
    "lose half of an eddy's surface amplitude and keep its interior (XiHe anticyclones), or keep the "
    "surface and lose the interior (GLONET cyclones), the latter as a mismatch in position rather than in amplitude. This suggests that physical consistency terms, for example "
    "between sea level and the depth-integrated density anomaly, could improve AI ocean forecasts below the surface. Likewise, lower profile RMSE does not imply better eddy "
    "structure: XiHe has among the lowest RMSE at 7-9 days but the weakest cyclones. This is consistent with the known "
    "tendency of point-wise scores to favour smooth fields (the double penalty; Crocker et al., 2020), although we have "
    "not tested that mechanism directly. Eddy-specific subsurface verification is "
    "therefore a necessary complement to surface eddy scores and Class-4 statistics."),
    P("Our results agree with Zu et al. (2026), who found for WenHai and two regional AI systems that low point-wise "
      "errors can coexist with dynamical imbalance. Their test is geostrophic balance over a whole region; ours adds a "
      "hydrostatic test and shows with Argo inside eddies that the imbalance appears as errors in the eddy interior. "
      "The two are complementary: theirs checks a forecast everywhere without observations, ours links the imbalance "
      "to the observed eddy structure."),
    P("The ranking test (Section 3.4) makes this concrete. Pooled over all eddies, a surface evaluation picks the "
      "same best and worst systems as a subsurface one, but it hides opposite moves within eddy types: it rates XiHe the "
      "worst system for anticyclones, whose interior XiHe keeps as well as the others, and GLONET one of the better "
      "systems for cyclones, whose interior it weakens. It would also overstate the AI advance: three of four AI systems "
      "rank above the physics-based GLO12 at the surface, but below the surface only WenHai does consistently. XiHe and GLONET are the two systems whose sea level drifts away from their "
      "own interior (Section 3.5), so the disagreement follows from the decoupling rather than from chance. "
      "LangYa's ranks need the caveat of Section 3.5, since its fields stay close to the initial analysis; its fall from "
      "second to last for anticyclones may reflect this. Evaluations of AI ocean forecasts should therefore report "
      "scores by eddy type and include at least one subsurface score."),
    P("Of the two a-priori expectations, the 'weaker AI eddies' expectation holds only for XiHe cyclones (and "
      "marginally GLONET cyclones), and the 'shallower AI eddies' expectation is not supported. WenHai and LangYa behave "
      "like the physics-based GLO12 (LangYa partly because it stays close to its initial state). The asymmetry between eddy types may reflect the deeper cyclone cores (350 m "
      "against 220 m), where AI systems may be less constrained by the surface fields they are trained to predict, "
      "but we cannot test this with one year of data. For XiHe the cause is clearer: it keeps the observed coupling but "
      "reproduces only 72-76% of the eddy sea level signal and misses a third of the eddies, so its weak cyclones "
      "come from smoothing of the sea surface height field, carried consistently into the interior."),
    P("Persistence is a strong baseline below the surface: within six days no system beats it by much, and GLO12 does "
      "not beat it on temperature profiles either, as also found by Zhang et al. (2026). This is expected because the "
      "subsurface anomaly evolves slowly over a few days; only at 7-9 days, when real eddies have moved, do the best "
      "forecasts pull ahead."),
    P("Limitations. (1) One year, and one region for the Argo verification (the steric test is repeated in the Gulf Stream); replication with 2023 and 2025 is planned. (2) Salinity is verified over the full year, but its "
      "reference is the outside-eddy Argo background only, its comparisons are not Holm-corrected, and it is not part "
      "of the ranking test. (3) Strength, accuracy and ranking use 100-400 m; the near-surface and 400-500 m layers are "
      "shown (Figure 4, Table 3) but not tested, and cyclone anomalies below 500 m are not assessed. (4) Eddies are "
      "detected from sea level, so eddies without a surface signal are missed, and amplitude ratios are relative to "
      "DUACS, which is itself smoothed. (5) GLO12 is compared unpaired because of its different initial date. "
      "(6) Displacement-corrected results use only eddies that the forecast found, which favours systems that miss "
      "weak eddies; the point-sampling results do not have this bias. (7) All four AI systems were trained on "
      "reanalysis data ending in 2017-2020, so 2024 is out of sample for all of them (Section 2.1).")]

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
    "Forecasts: OceanBench public archive, s3.waw3-1.cloudferro.com/oceanbench-bucket (no login). Argo: Argo GDAC via "
    "Ifremer ERDDAP (Argo, 2000). Sea level: CMEMS SEALEVEL_GLO_PHY_L4_MY_008_047 (DUACS). Climatology: World Ocean "
    "Atlas 2023 (NOAA NCEI). Code for all steps (scripts/poc, s2-s8) is in the project repository and will be made "
    "public with the paper.")]

s += [P("References", h1)]
refs = [
    "Argo (2000). Argo float data and metadata from Global Data Assembly Centre (Argo GDAC). SEANOE. https://doi.org/10.17882/42182",
    "Chaigneau, A., Le Texier, M., Eldin, G., Grados, C., &amp; Pizarro, O. (2011). Vertical structure of mesoscale eddies in the eastern South Pacific Ocean: A composite analysis from altimetry and Argo profiling floats. <i>Journal of Geophysical Research</i>, 116, C11025.",
    "Chelton, D. B., Schlax, M. G., &amp; Samelson, R. M. (2011). Global observations of nonlinear mesoscale eddies. <i>Progress in Oceanography</i>, 91, 167-216.",
    "Crocker, R., Maksymczuk, J., Mittermaier, M., Tonani, M., &amp; Pequignet, C. (2020). An approach to the verification of high-resolution ocean models using spatial methods. <i>Ocean Science</i>, 16, 831-845.",
    "Cui, Y., et al. (2025). Forecasting the eddying ocean with a deep neural network. <i>Nature Communications</i>, 16. https://doi.org/10.1038/s41467-025-57389-2",
    "El Aouni, A., et al. (2025). GLONET: Mercator's end-to-end neural global ocean forecasting system. <i>JGR: Machine Learning and Computation</i>. https://doi.org/10.1029/2025JH000686",
    "Hersbach, H. (2000). Decomposition of the continuous ranked probability score for ensemble prediction systems. <i>Weather and Forecasting</i>, 15, 559-570.",
    "Holm, S. (1979). A simple sequentially rejective multiple test procedure. <i>Scandinavian Journal of Statistics</i>, 6, 65-70.",
    "Locarnini, R. A., et al. (2024). World Ocean Atlas 2023, Volume 1: Temperature. NOAA Atlas NESDIS 89.",
    "Mason, E., Pascual, A., &amp; McWilliams, J. C. (2014). A new sea surface height-based code for oceanic mesoscale eddy tracking. <i>Journal of Atmospheric and Oceanic Technology</i>, 31, 1181-1188.",
    "McDougall, T. J., &amp; Barker, P. M. (2011). Getting started with TEOS-10 and the Gibbs Seawater (GSW) Oceanographic Toolbox. SCOR/IAPSO WG127.",
    "Mittermaier, M. P. (2014). A strategy for verifying near-convection-resolving model forecasts at observing sites. <i>Weather and Forecasting</i>, 29, 185-204.",
    "Nagano, A., et al. (2014). Origin of near-surface high-salinity water observed in the Kuroshio Extension region. <i>Journal of Oceanography</i>, 70, 389-403.",
    "OceanBench (2025). Mercator Ocean, NeurIPS Datasets and Benchmarks. github.com/mercator-ocean/oceanbench",
    "Pegliasco, C., Delepoulle, A., Mason, E., Morrow, R., Faugère, Y., &amp; Dibarboure, G. (2022). META3.1exp: A new global mesoscale eddy trajectory atlas derived from altimetry. <i>Earth System Science Data</i>, 14, 1087-1107.",
    "Roemmich, D., &amp; Gilson, J. (2009). The 2004-2008 mean and annual cycle of temperature, salinity, and steric height in the global ocean from the Argo Program. <i>Progress in Oceanography</i>, 82, 81-100.",
    "Ryan, A. G., et al. (2015). GODAE OceanView Class 4 forecast verification framework: Global ocean inter-comparison. <i>Journal of Operational Oceanography</i>, 8(sup1), s98-s111.",
    "Sun, W., Dong, C., Wang, R., Liu, Y., &amp; Yu, K. (2017). Vertical structure anomalies of oceanic eddies in the Kuroshio Extension region. <i>Journal of Geophysical Research: Oceans</i>, 122(2). https://doi.org/10.1002/2016JC012226",
    "Taburet, G., et al. (2019). DUACS DT2018: 25 years of reprocessed sea level altimetry products. <i>Ocean Science</i>, 15, 1207-1224.",
    "Wang, X., et al. (2024). XiHe: A data-driven model for global ocean eddy-resolving forecasting. arXiv:2402.02995.",
    "Yang, N., Wang, C., Zhao, Z., Zhao, M., Zheng, H., Zhang, B., Wang, F., &amp; Li, X. (2026). LangYa: A large AI model for global ocean forecasting. <i>Science Bulletin</i>. https://doi.org/10.1016/j.scib.2026.08.001 (preprint arXiv:2412.18097, 2024).",
    "Zhang, X., Cui, Y., Li, F., Zhou, S., Wu, G., Jing, Z., &amp; Wu, L. (2026). An end-to-end machine-learning system for global eddy-resolving ocean forecast. <i>Science Advances</i>, 12, eaeh9058.",
    "Zhang, Z., Zhang, Y., Wang, W., &amp; Huang, R. X. (2013). Universal structure of mesoscale eddies in the ocean. <i>Geophysical Research Letters</i>, 40, 3677-3681.",
    "Zu, Z., Yuan, Y., Ling, T., et al. (2026). A multidimensional evaluation framework for artificial intelligence-based ocean state forecasts. arXiv:2611.04892.",
]
s += [Paragraph(r, ref) for r in refs]

s += [PageBreak(), P("Supporting Information", h1)]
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
