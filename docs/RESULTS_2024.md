# Full-year 2024 results (52 weekly runs)

Same method as POC v3 (docs/POC_RESULTS.md): DUACS ADT / model zos eddies with one shared detector (1/4 deg,
700 km high-pass), Argo anomaly vs WOA23 + local outside-eddy background, scored at lead = valid date minus each
system's own initial date (1-9 days), persistence = GLO12 nowcast of the AI start date held fixed.
Full outputs: docs/full2024/ (report, summary CSV, composites figure).

Data: 52 weekly runs x 5 sources (GLO12, WenHai, XiHe, GLONET, nowcast), Jan-Mar stored full depth, Apr-Dec stored
"lite" (90-460 m, leads 1-9; ~0.5 GB per run). All runs are scored on 100-450 m only so both parts count alike.
6,074 QC'd Argo profiles; 749 inside strong anticyclones, 1,092 inside strong cyclones (r >= 50 km, amp >= 5 cm),
115 floats. GLO12 lead-0 check comes from Jan-Mar only (lite runs have no lead 0).

## Pass checks
- Initial state vs same-day observed eddies: GLO12 matched 87%, centre error 27 km; persistence 93%, 18 km (method floor).
- Observed composites: anticyclone +2.18 C (max at 220 m), cyclone -2.33 C (max at 350 m), outside +0.11 C.
- Synthetic perfect forecast + 0.5 C noise: ratio 1.01, slope 1.00.

## Strength (100-400 m regression slope, 1.0 = observed; all leads, 95% CI by float)
| system | AC point | AC shifted | C point | C shifted | matched |
|---|---|---|---|---|---|
| GLO12 | 0.88 | 0.91 | 0.87 | 0.90 | 87% |
| WenHai | 0.90 | 0.92 | 0.85 | 0.88 | 87% |
| XiHe | 0.87 | 0.92 | **0.74** | **0.75** | 65% |
| GLONET | 0.87 | 0.88 | 0.79 | 0.81 | 78% |
| persistence | 0.87 | 0.90 | 0.87 | 0.92 | 89% |

## What holds (Holm-adjusted)
1. **XiHe cyclones are too weak**: slope -0.13 vs GLO12 and vs persistence (p_holm < 0.01), unchanged after
   displacement correction (-0.15 / -0.17). XiHe also detects fewest forecast eddies (65% matched).
2. **WenHai keeps anticyclones better than persistence at lead 7-9**: slope +0.11 (point, p_holm < 0.01),
   +0.09 shifted (p_holm = 0.01); HiRA CRPS -0.17 [-0.26, -0.08]. Persistence decays at 7-9 days because the
   eddy moves; WenHai is the only system that clearly beats it.
3. **No AI system differs from GLO12 in anticyclone strength** (all |diff| <= 0.03, p_holm = 1).
4. **GLONET** is worse than persistence on CRPS outside eddies (+0.08 [+0.05, +0.12]); its cyclone slope is lower
   (-0.08 vs persistence, p_holm = 0.05) but not significant after displacement correction.

## What the full year changed vs the POC (Jan-Mar)
- POC: "GLONET anticyclones weaker than persistence (-0.09, p = 0.01)". Full year: -0.00 to -0.01, p_holm = 1.
  **Not robust; dropped.** It was a Q1 feature.
- POC: "nothing beats persistence within 9 days". Full year: WenHai beats it for anticyclones at lead 7-9.
- XiHe "misses eddies" holds; the full year adds that the cyclones it does have are too weak.

## Limits
- One year, one region; GLO12 compared unpaired (it never shares a profile-lead pair with the AI runs).
- CRPS absolute CIs are wide (float clustering); paired differences are the reliable part.
- Sampling depth 100-450 m only, so the composite figure shows nothing above 100 m for forecasts.

## Robustness of the slope differences (s7e_cluster_ci.py, s7f_leave_month_out.py)
Rule: a difference counts only if the 95% CI excludes 0 and p_holm < 0.05 under all three resampling units
(float, observed eddy x week, week) and its sign survives leaving out any one calendar month.
The float bootstrap is the widest of the three (floats stay inside one eddy for months), so it is the binding one.

| difference (slope) | float | eddy-week | week | leave-month-out range | verdict |
|---|---|---|---|---|---|
| XiHe - persistence, cyclone, all, point (-0.13) | p<0.01 | p<0.01 | p<0.01 | -0.15 to -0.11 | **robust** |
| XiHe - GLO12, cyclone, all, point (-0.13, unpaired) | p<0.01 | p<0.01 | p<0.01 | - | **robust** |
| XiHe - persistence, cyclone, all, shifted (-0.17) | 0.01 | <0.01 | <0.01 | -0.24 to -0.14 | **robust** |
| WenHai - persistence, anticyclone, 7-9, point (+0.11) | <0.01 | 0.01 | <0.01 | +0.08 to +0.13 | **robust** |
| WenHai - persistence, anticyclone, 7-9, shifted (+0.09) | 0.04 | 0.08 | 0.04 | +0.06 to +0.11 | borderline after adding LangYa (more tests, stricter Holm) |
| GLONET - persistence, cyclone, all, point (-0.08) | 0.05 | <0.01 | 0.01 | -0.10 to -0.07 | borderline, small |
| GLONET - GLO12, cyclone, all (-0.08, unpaired) | 1.00 | <0.01 | <0.01 | - | not robust (float) |
| WenHai - persistence, cyclone, all, point (-0.03) | <0.01 | 0.08 | 0.05 | - | not robust; too small anyway |

## Against the proposal and research plan (Nov 2026)
Same as planned: question, region, Argo-in-eddy composites, DUACS + py-eddy-tracker, WOA23 anomalies, lead 1-9,
lead 0 excluded, block bootstrap by float, persistence baseline, decision rule "CI excludes 0".
Added (stronger than planned): equal-information leads, displacement-corrected sampling, HiRA CRPS, Holm,
local background, extra clustering checks.

Changed or not yet done:
| plan item | status | effect |
|---|---|---|
| Period 2023-2025 | 2024 only (internet) | biggest gap: a second year is the replication test |
| T and S | T only | salinity is in the plan's measures; S is stored in Argo, not downloaded for forecasts |
| Primary measure: strength ratio at core depth | replaced by 100-400 m band composite + slope | core-depth ratio was shown biased (POC v1); keep as secondary, explain in Methods |
| Core-depth error | done (s7g, section A below) | composite centroid; argmax core too noisy to use |
| Depth 0-500 m | scored 100-450 m | lite download; anticyclone core at 220 m, cyclone at 350 m are inside |
| Surface vs subsurface error for the same eddies (figure 3, by-product) | done (s7g, section B below) | |
| LangYa (2024) | included (52 runs, ~4 GB, leads 1-7) | see LangYa section |
| GLO36V1 | not included | 2023 only; needs 2023 |
| META3 cross-check of eddy counts | not done | optional |
| Reproduce OceanBench Class-4 RMSE (step 6 check) | regional RMSE done (s7g, section C) | not the same region/depth as OceanBench, so only the pattern is compared |
| Leave-one-month-out (step 8 check) | done for headline results | all signs kept |
| Example eddy cross-section (figure 4) | not done | |

Competing expectations: (a) "AI weaker/shallower than physics" holds for XiHe cyclones only; (b) "no systematic
difference" holds for WenHai and GLONET vs GLO12 in anticyclones. Depth: no system is shallower (see A).

## Structure, surface vs subsurface, RMSE (s7g_structure.py, docs/full2024/s7g_*)
**A. Core depth (composite, 100-450 m).** Argo cores: anticyclone ~220-240 m, cyclone ~350 m. Depth of max anomaly
is too flat to locate (CIs +-100 m), so the anomaly-weighted centroid is used. Anticyclones: no system differs from
Argo (all within +-3 m, CIs include 0). Cyclones: every system, persistence included, puts the centroid 2-7 m deeper
than Argo (CIs exclude 0); AI systems +5 to +7 m vs persistence +2 to +3 m. Physically negligible (< one 10 m level),
and shared with the initial state, so **no system makes eddies shallower**; expectation (a) "shallower" not supported.

**B. Surface vs subsurface for the same eddies (matched, shifted).**
- XiHe anticyclones: surface amplitude only 0.41-0.54 of DUACS, yet subsurface strength 0.92-0.93, as good as GLO12.
- GLONET cyclones: surface amplitude 0.90 (normal), subsurface 0.78-0.82 (weak).
- XiHe cyclones: surface 0.58-0.72 and subsurface 0.74-0.75 (both weak).
- Across systems: Spearman(surface amplitude ratio, subsurface strength) = +0.75 for cyclones (p<0.01), +0.09 for
  anticyclones (p=0.74), n=18 with LangYa. Per pair (pooled terciles) there is no monotonic link.
- So **surface eddy amplitude is not a reliable guide to subsurface strength**, in both directions. This is the
  proposal's by-product question, and it now has an answer. Caveat: the low-surface-amplitude anticyclone group is
  mostly XiHe, and only eddies the forecast found are included (XiHe matched 65%).

**C. Temperature RMSE at all Argo profiles, 100-450 m (lead 1-9).** At leads 5-9 the AI systems have lower RMSE
(1.04-1.26 C) than GLO12 (1.21-1.40) and persistence (1.01-1.36); bias +0.02 to +0.12 C. This matches the published
pattern (AI beats GLO12 on RMSE). Yet XiHe, with one of the lowest RMSEs at 7-9 days, has the weakest cyclones:
**lower RMSE does not mean better eddy structure**, which is why eddy-specific verification is needed.

## LangYa (added 2026-11-18; 52 runs, 7 lead days, so lead group 7-9 = lead 7 only)
Matched 89% of eddies, centre error 24 km. Strength (all leads, slope): anticyclone 0.88 point / 0.89 shifted,
cyclone 0.88 / 0.88, the same as GLO12 (0.88/0.91, 0.87/0.90). No LangYa difference vs GLO12 or persistence survives
all three bootstrap units. CRPS close to persistence. Core depth like the others. LangYa joins the "no systematic
difference" group. Adding it raises the number of tests, so Holm is stricter: the WenHai shifted result and the GLONET
cyclone result became borderline (table above); the XiHe cyclone result and the WenHai point result are unchanged.

## Win rate (s7i_win_rate.py): how often is a forecast closer to Argo than persistence?
Error = temperature RMSE over 100-450 m at the profile (point sampling). Paired on the same profile, run and valid day.
50% = no better than holding the initial state. Selected (95% CI by float; full table docs/full2024/s7i_win_rate.txt):

| | anticyclone all | anticyclone 7-9 | cyclone all | cyclone 7-9 | outside all |
|---|---|---|---|---|---|
| GLO12 | 51% | 53% | 56% | **62%** | 48% |
| WenHai | **55%** | **56%** | 54% | **60%** | 51% |
| XiHe | 48% | 51% | 46% (37% at 1-3) | 55% | **53%** |
| GLONET | **41%** | 48% | **43%** | 50% | **42%** |
| LangYa | 49% | 49% | 52% | 59% (n=147) | 50% |
Bold = CI excludes 50% (GLONET bold = worse than persistence).

Which forecast is closest when all six are available (AI lead 2-7; no-skill share 16.7% each): no system is closest
much more often than chance. GLO12 and persistence ~19-21% in eddies; XiHe 23% outside eddies; **WenHai only 11-12%
everywhere**, although it beats persistence most consistently. WenHai is rarely the single best but seldom far off
(smooth, middle-of-the-pack fields); XiHe is more often either best or worst.

What this means for "which forecast is more likely right on the day": on average, inside eddies WenHai (and at 7-9
days GLO12) beat persistence in 55-62% of cases; GLONET loses to persistence in ~58% of cases; nothing wins by much in
the first days. Per case the advantage is small (a 55% win rate is close to a coin toss).

## Sea level vs subsurface heat, and eddy heat content (s7j_ssh_heat.py, s7k_r2_diff.py)
eta' = local SSH anomaly (field minus Gaussian large-scale part, sigma 130 km); T' = 100-450 m mean anomaly.
Observed pair DUACS + Argo; forecast pair = the forecast's own zos and T at the same place and valid day.

**Coupling kept on average.** Argo/DUACS: 0.14 C per cm (anticyclones, r 0.74), 0.12 C per cm (cyclones, r 0.91).
All forecasts within 0.01 C/cm, except GLONET cyclones 0.096 (23% less, CI excludes 0). XiHe keeps the coupling but
reproduces only 69-79% of the observed eta' (others 88-95%): its weak cyclones come from weak SSH eddies.

**Errors decoupled in AI.** R2 of subsurface error on surface error: persistence 0.50-0.60, GLO12 the same
(-0.01 [-0.07, +0.05]); AI lower on the same pairs: WenHai -0.06, LangYa -0.05, XiHe -0.11, GLONET -0.21 (all eddies;
XiHe/GLONET up to -0.24/-0.28 in one eddy type, Holm p<0.01). Physics-based errors stay coherent between surface and
interior (hydrostatic/geostrophic balance); AI errors partly do not.

**Heat content, 100-450 m (kJ/cm2).** Argo eddies +310 (anticyclones), -337 (cyclones). Forecasts underestimate by
12-18% (anticyclones) and 10-15% (cyclones); XiHe cyclones 25% (83 kJ/cm2). Persistence deficit in anticyclones grows
from 7% (1-3 d) to 26% (7-9 d); WenHai 15% at 7-9 d. RMSE 104-215 kJ/cm2, as large as the signal.

Not yet checked for these two analyses: other bootstrap units and leave-one-month-out.

## Robustness of the coupling results, depth sensitivity, training periods (2026-11-18)
**Coupling (s7k_r2_diff.py, three resampling units + leave-one-month-out).** R2 reductions vs persistence hold under
float, eddy-week and week units and keep their sign for every month left out: XiHe (-0.11 all, -0.24 AC, -0.14 C),
GLONET (-0.21, -0.24, -0.28), WenHai anticyclones (-0.12). LangYa (-0.05 to -0.07) borderline; GLO12 never differs.
Coupling slope: GLONET cyclones -0.028 C/cm robust in all units; the -0.01 C/cm of the other systems is shared by
persistence (comes from the initial state).

**XiHe cyclone deficit by quarter** (vs persistence): Q1 -0.08, Q2 -0.13, Q3 -0.07, Q4 -0.17, all CIs exclude 0.
Vs GLO12 the gap is smaller in Q1 (0.74 vs 0.77) and largest in Q4 (0.74 vs 0.91); Q4 has the most pairs.

**Depth sensitivity (s7l_depth_sensitivity.py, 13 full-depth Jan-Mar runs, LangYa excluded).** 10-500 m vs 100-400 m:
every system's slope within 0.02, ranking unchanged; 10-100 m and 400-500 m layers within ~0.1. Argo cyclone anomaly
still about -1.4 C at 500 m in this subset; below 541-644 m the AI systems have no data.

**Training periods (web check).** XiHe GLORYS12 1993-2020; LangYa 1993-2019; GLONET 1993-2017 or 1993-2020 (two
versions in Mercator slides; paper to confirm); WenHai not confirmed. So 2024 (and 2025) are out of sample for at
least three systems; 2023 would also be out of sample for these three.

**Steric test size (HEAD only, one run, 2 lead days, 0-545 m, T+S+zos):** GLO12 407 MB, LangYa 116, XiHe 80,
WenHai 40, GLONET 11; total ~654 MB per run. Every 4th week (13 runs) ~8.5 GB; 6 runs ~4 GB.

## One band for all measures (2026-11-18, after review)
Coupling, heat content, RMSE, win rate and core depth now all use 100-400 m (the primary band fixed before the
full-year run); earlier sections of this file quote 100-450 m values for these analyses and are superseded by
docs/full2024/s7g_*, s7i_*, s7j_*, s7k_* and by the manuscript. Changes that matter: WenHai's all-lead win rate in
anticyclones is 54% with an interval including 50% (7-9 d: 57%, significant); heat content anomalies +269/-286 kJ/cm2,
XiHe cyclones -26%. New measure: heat per cm of eddy-mean SSH, (mean T'f/mean T'o)/(mean eta'f/mean eta'o):
0.95-1.04 for all systems except XiHe anticyclones 1.13 [1.07, 1.19] (SSH 0.76 of observed, interior 0.86), which
reconciles the detector-amplitude result (41-54%) with the unchanged dT'/deta' slope (slope with intercept measures
co-variation only).

## Denominator check and GLONET core (s7m_residual_core.py, 2026-11-18)
R2 can drop because total error is smaller. Residual SD = SD(dT')*sqrt(1-R2), all eddies and leads, minus persistence
(0.76 C): XiHe +0.06 [+0.01, +0.10], GLONET +0.08 [+0.02, +0.12] (XiHe anticyclones +0.09, GLONET cyclones +0.16;
at 1-3 d +0.08 and +0.07); WenHai -0.05, LangYa -0.01, GLONET anticyclones -0.05 (CI includes 0). So real decoupling
(extra subsurface error the surface does not show) only in XiHe and GLONET; WenHai/LangYa R2 drops = smaller errors.
GLONET cyclones by distance from observed centre: core (r/R<0.5) T 0.80 vs eta 0.89, rim T 0.97 vs eta 0.86 -> it
flattens the cold core, not the sea level; explains through-origin 0.79 and low slope vs eddy-mean ratio ~0.96.

## Steric consistency test (s5b_steric_extract.py, s7n_steric.py; 2026-11-19)
13 runs (every 4th week), day 1 and day 7 (LangYa day 6), each forecast's own T, S (0-541 m) -> steric height,
1/4 deg, same Gaussian high-pass as zos. Download ~8.5 GB (65 files).
Share of eddy-scale SSH variance NOT explained by own steric height: GLO12 13% (day 1 and day 7), WenHai and LangYa
the same (<=0.4 pt). XiHe day 7 20% (+7.0 [+5.3, +8.7] pt vs GLO12), GLONET 25% (+11.6 [+10.3, +13.0]); day 1 both
close to GLO12. Steric per unit SSH: XiHe day 1 0.61 vs 0.56 (SSH damped relative to interior from day 1), GLONET day 7
0.51 vs 0.56 (too little density anomaly under SSH). Mainly thermosteric; T-S correlation within 0.02 of GLO12.
Independent confirmation of the residual-SD result: decoupling only in XiHe and GLONET, and it grows over the forecast.

### Steric slope split (2026-11-19, from s7n_steric_fields.csv)
slope = r x amplitude ratio SD(h')/SD(zos'). Paired diff vs GLO12 [95% CI over 13 runs]:
- XiHe day 1: r same (0.93), amplitude ratio 0.653 vs 0.600 (+0.053 [+0.045,+0.061]); thermosteric slope +0.086, halosteric -0.037.
- XiHe day 7: r 0.895 vs 0.933 (-0.038); amplitude +0.017 [+0.010,+0.024] -> slope drop 0.61->0.55 is mostly the correlation loss.
- GLONET day 7: r 0.869 vs 0.933 (-0.065); amplitude -0.004 [-0.015,+0.007] -> lower slope (0.51) is all correlation loss (spatial mismatch), not too little density anomaly.
- WenHai, LangYa day 7: all diffs within 0.007.
Manuscript 3.8 earlier quoted mixed-day thermosteric diffs (+0.05/-0.03, mean of both days); replaced.

### Published ablations and design (checked 2026-11-19 from the original papers)
- XiHe (arXiv 2402.02995): no ablation. SSH + T/S/U/V (23 levels to 643 m) in one network; non-autoregressive, direct per lead (LangYa paper notes separate models per lead); MSE loss; no physical constraint. Trained 1993-2020.
- GLONET (arXiv 2412.05454, JGR:MLC 2025): no ablation. Autoregressive 1-day steps, pre-train 1 day then fine-tune on 4-day rollouts; FNO (large scale) + CNN (small scale), 1/4 deg; loss "e.g. MSE"; geostrophy/MLD only as diagnostics.
- WenHai (Nat Commun 2025, s41467-025-57389-2): no ablation in main text (supplement not read). Predicts daily tendency added to current state; autoregressive, fine-tuned on 5-day rollouts; bulk formulae for fluxes; loss weighted to upper ocean; Swin backbone; 23 levels to 643 m. Trained 1993-2018, validated 2019 -> WenHai training period confirmed.
- LangYa (arXiv 2412.18097): ablations only in supplement (field errors). Direct lead 1-7 via time embedding; thermocline-weighted L1 loss; outputs T/S/U/V at 32 levels to 541 m; SSH listed as input, not output.
- Check: RMS zos change between the two stored valid days (13 runs): GLO12 8.1 cm, WenHai 6.0, XiHe 5.1, GLONET 6.3, LangYa 1.2 cm -> LangYa SSH nearly persistent; its steric consistency may partly reflect staying near the initial state.

### Salinity pilot vs Argo (s7o, 2026-11-19; no extra download)
13 steric runs x 2 valid days, point sampling, 100-400 m, reference = local outside-eddy Argo background (no WOA S).
In-eddy: 40 AC / 70 C profiles. Argo S anomaly +0.106 / -0.186 psu. Strength (through origin) GLO12 0.78 [0.25,1.05] / 0.90 [0.68,0.98].
Cyclones vs GLO12: GLONET -0.09 [-0.12,-0.01], XiHe -0.06 [-0.11,+0.03], LangYa -0.11 [-0.20,+0.01], WenHai -0.01. AC: all CIs wide.
T on same profiles reproduces XiHe cyclone -0.12 [-0.15,-0.05] -> subset representative. Full output data/poc2/s7o_salinity.txt.

### Steric test repeated in the Gulf Stream (2026-11-19; 25-45N 80-40W, same 13 runs, ~1 GB, data/poc2/steric_gs)
GLO12 unexplained 39% (day 1) / 38% (day 7): the upper 541 m explains less SSH than in KE (deep/barotropic signal); halosteric slope -0.46.
Drift day1->day7 of the unexplained share minus GLO12's change [95% CI over runs]:
  KE: WenHai +0.3 [+0.1,+0.6], XiHe +7.0 [+5.9,+8.0], GLONET +10.1 [+9.1,+11.2], LangYa -0.1 [-0.4,+0.1]
  GS: WenHai +0.5 [-0.1,+1.1], XiHe +10.3 [+8.9,+11.7], GLONET +15.6 [+14.4,+17.2], LangYa +0.4 [-0.6,+1.5]
GS XiHe: day 1 unexplained 31% (LOWER than GLO12, r 0.83 vs 0.78), amplitude ratio +0.087 [+0.079,+0.095] day 1, +0.047 day 7.
GS GLONET day 7: r 0.65 vs 0.79; amplitude +0.029 (small). -> drift of XiHe and GLONET replicates; WenHai/LangYa do not drift.
Outputs: data/poc2/s7n_steric_gs.txt, s7n_steric_fields_gs.csv; Figure 8 now 2x2 (KE, GS; unexplained, amplitude ratio).
Bug note: first GS run of s7n overwrote nothing (a parameter/loop-variable clash wrote *eddy files, deleted); fixed.

### GLO12-coarse test (s7p, 2026-11-19): resolution vs architecture for GLONET
GLO12 block-averaged to 1/4 deg and cut to GLONET levels (6 in 90-460 m; 9 in 0-541 m). Output data/poc2/s7p_glo12_coarse.txt.
- Steric: GLO12-coarse = GLO12 (drift -0.03 KE, -0.06 GS points). GLONET drift vs GLO12-coarse +10.1 [+9.1,+11.2] KE, +15.7 [+14.4,+17.3] GS -> NOT a resolution effect.
- Argo cyclones: coarsening alone 0.87 -> 0.82 (core 0.89 -> 0.83); GLONET vs GLO12-coarse -0.03 [-0.06,+0.06] (core -0.05, n.s.) -> most of GLONET's weaker cyclone interior IS resolution. GLONET rim mean ratio 0.96 vs 0.81 coarse (+0.15 [+0.08,+0.25]) is not. Anticyclones: coarsening -0.01.
- Field movement day1->day7 (RMS of high-passed change, KE): zos' GLO12 7.0 cm, WenHai 5.4, XiHe 3.9, GLONET 5.8, LangYa 0.9; h' 4.8/3.8/3.4/3.6/0.7 cm; T' 0.80/0.63/0.50/0.58/0.11 C -> LangYa near-persistent above and below the surface.

### Surface vs subsurface ranking (s7q, 2026-11-23; advisor's suggestion)
Fixed before computing (script docstring): identical in-eddy pairs, leads 1-7 (AI clock), keys common to all 5 systems + persistence.
Surface (vs DUACS): S1 eta' RMSE, S2 match rate, S3 |1-amp ratio|, S4 centre distance. Subsurface (vs Argo): U1 |1-strength|,
U2 |1-heat ratio|, U3 100-400 m RMSE, U4 win rate vs persistence. Mean of 4 ranks per view; 'differ' if best system differs or
95% CI of Kendall tau includes 0 (1000 float bootstrap).
Mean ranks surface / subsurface (GLO12, WenHai, XiHe, GLONET, LangYa):
  AC  3.00/3.38, 1.75/1.25, 5.00/3.12, 3.25/3.50, 2.00/3.75; tau 0.00 [-0.32,+0.80] -> differ
  C   3.00/2.50, 2.75/2.50, 4.50/4.75, 2.75/4.25, 2.00/1.00; tau +0.67 [+0.00,+0.95] -> differ
  all 3.50/2.25, 1.75/1.75, 4.75/4.75, 3.25/4.00, 1.75/2.25; tau +0.67 [+0.32,+1.00] -> agree
Same best system in 58/54/48% of resamples. Outputs data/poc2/s7q_surface_vs_subsurface.txt, s7q_ranks.csv; Figure 9; Table 5.
Correction/checks (2026-11-23, after review): the 'same-day' design gives AI leads 2-7 and GLO12 leads 1-6 (GLO12 one day
fresher; AI lead 1 = GLO12 lead 0, never scored). Text said "1-7"; fixed. XiHe AC subsurface 3.12 = second (text said third; fixed).
Checks (s7q variants): equal-lead (own leads 1-7, unpaired): tau AC +0.44 [-0.32,+0.89], C +0.53 [0,+1], all +0.74 [+0.40,+1]
  -> differ/differ/agree; XiHe AC only last -> joint 4th; LangYa ranks above GLO12 below surface (2.50 vs 2.75).
  four-1-9 (no LangYa, own leads 1-9, GLO12 1-8): tau AC +0.33, C +0.18 (both CI to 0), all +0.67 -> differ/differ/agree;
  GLO12 first for cyclones below surface. GLONET cyclone fall in all three.
GLO12 vs AI: surface 3 of 4 AI rank above GLO12 (all eddies); below surface only WenHai consistently.

### Full-year full-column T, S, sigma-0 (s5c download + s7s, 2026-11-30)
All 52 runs, 0-541 m T+S (fc_full, 559 files, 14 GB on disk); composites 10-500 m. Layer strengths with 95% float-bootstrap CIs (manuscript Table 3):
```
Full-year full-column composites: 2231 in-eddy pairs per system (approx.), leads >= 1, point sampling.
Strength by layer = through-origin slope of forecast on observed layer-mean anomaly [95% float bootstrap].

== T (C)
   anticyclone 10-100 m  Argo mean +1.460: glo12 0.85 [0.75,0.94]  wenhai 0.88 [0.81,0.94]  xihe 0.80 [0.68,0.90]  glonet 0.81 [0.73,0.88]  langya 0.89 [0.82,0.94]  persistence 0.85 [0.75,0.93]
   anticyclone 100-400 m Argo mean +2.169: glo12 0.88 [0.77,0.95]  wenhai 0.90 [0.82,0.94]  xihe 0.87 [0.75,0.93]  glonet 0.87 [0.80,0.91]  langya 0.88 [0.81,0.91]  persistence 0.87 [0.79,0.92]
   anticyclone 400-500 m Argo mean +1.867: glo12 0.86 [0.82,0.89]  wenhai 0.86 [0.83,0.89]  xihe 0.88 [0.83,0.90]  glonet 0.86 [0.83,0.89]  langya 0.85 [0.81,0.88]  persistence 0.84 [0.81,0.89]
   cyclone     10-100 m  Argo mean -1.122: glo12 0.64 [0.54,0.71]  wenhai 0.67 [0.59,0.73]  xihe 0.67 [0.59,0.72]  glonet 0.76 [0.65,0.86]  langya 0.70 [0.63,0.75]  persistence 0.72 [0.64,0.76]
   cyclone     100-400 m Argo mean -2.342: glo12 0.87 [0.77,0.89]  wenhai 0.85 [0.78,0.86]  xihe 0.74 [0.71,0.81]  glonet 0.79 [0.76,0.86]  langya 0.88 [0.85,0.90]  persistence 0.87 [0.83,0.89]
   cyclone     400-500 m Argo mean -2.362: glo12 0.91 [0.86,0.93]  wenhai 0.90 [0.86,0.92]  xihe 0.81 [0.78,0.89]  glonet 0.85 [0.84,0.90]  langya 0.92 [0.89,0.95]  persistence 0.91 [0.89,0.95]

== S (psu)
   anticyclone 10-100 m  Argo mean +0.056: glo12 0.79 [0.71,0.89]  wenhai 0.81 [0.74,0.90]  xihe 0.81 [0.71,0.92]  glonet 0.82 [0.74,0.89]  langya 0.83 [0.77,0.91]  persistence 0.79 [0.71,0.89]
   anticyclone 100-400 m Argo mean +0.083: glo12 0.83 [0.71,0.96]  wenhai 0.85 [0.76,0.92]  xihe 0.86 [0.73,1.00]  glonet 0.83 [0.77,0.90]  langya 0.84 [0.78,0.91]  persistence 0.81 [0.72,0.92]
   anticyclone 400-500 m Argo mean +0.067: glo12 0.79 [0.71,0.86]  wenhai 0.82 [0.74,0.88]  xihe 0.84 [0.77,0.89]  glonet 0.68 [0.60,0.74]  langya 0.78 [0.71,0.84]  persistence 0.76 [0.68,0.83]
   cyclone     10-100 m  Argo mean -0.139: glo12 0.85 [0.71,0.93]  wenhai 0.85 [0.73,0.90]  xihe 0.75 [0.70,0.84]  glonet 0.70 [0.64,0.76]  langya 0.87 [0.75,0.92]  persistence 0.87 [0.76,0.91]
   cyclone     100-400 m Argo mean -0.178: glo12 0.89 [0.81,0.92]  wenhai 0.89 [0.83,0.91]  xihe 0.83 [0.80,0.92]  glonet 0.82 [0.79,0.86]  langya 0.90 [0.87,0.93]  persistence 0.90 [0.86,0.92]
   cyclone     400-500 m Argo mean -0.125: glo12 0.92 [0.80,0.94]  wenhai 0.90 [0.78,0.94]  xihe 0.89 [0.76,0.95]  glonet 0.88 [0.83,1.01]  langya 0.90 [0.79,0.94]  persistence 0.90 [0.78,0.93]

== D (kg/m3)
   anticyclone 10-100 m  Argo mean -0.245: glo12 0.86 [0.78,0.92]  wenhai 0.89 [0.81,0.94]  xihe 0.80 [0.69,0.86]  glonet 0.79 [0.72,0.85]  langya 0.91 [0.84,0.94]  persistence 0.87 [0.79,0.92]
   anticyclone 100-400 m Argo mean -0.263: glo12 0.88 [0.79,0.93]  wenhai 0.90 [0.84,0.94]  xihe 0.86 [0.76,0.92]  glonet 0.83 [0.75,0.87]  langya 0.86 [0.81,0.89]  persistence 0.87 [0.81,0.90]
   anticyclone 400-500 m Argo mean -0.211: glo12 0.86 [0.80,0.90]  wenhai 0.85 [0.82,0.90]  xihe 0.84 [0.79,0.88]  glonet 0.85 [0.82,0.90]  langya 0.84 [0.80,0.89]  persistence 0.83 [0.78,0.89]
   cyclone     10-100 m  Argo mean +0.125: glo12 0.72 [0.63,0.78]  wenhai 0.73 [0.64,0.78]  xihe 0.66 [0.55,0.75]  glonet 0.72 [0.57,0.84]  langya 0.73 [0.65,0.77]  persistence 0.76 [0.66,0.82]
   cyclone     100-400 m Argo mean +0.361: glo12 0.90 [0.84,0.91]  wenhai 0.88 [0.84,0.90]  xihe 0.79 [0.75,0.85]  glonet 0.85 [0.80,0.92]  langya 0.90 [0.87,0.92]  persistence 0.90 [0.87,0.92]
   cyclone     400-500 m Argo mean +0.280: glo12 0.95 [0.89,0.97]  wenhai 0.94 [0.88,0.96]  xihe 0.85 [0.82,0.89]  glonet 0.91 [0.86,0.92]  langya 0.96 [0.91,0.97]  persistence 0.95 [0.91,0.97]

== Salinity 100-400 m, full year: strength and RMSE; difference from GLO12 [95% float bootstrap, unpaired]
-- anticyclone: Argo mean +0.083 psu
   glo12       n=  911 strength 0.83 [0.71,0.96]  RMSE 0.116
   wenhai      n=  901 strength 0.85 [0.76,0.93]  RMSE 0.106  (vs GLO12: strength +0.01 [-0.04,+0.06], RMSE -0.011 [-0.020,-0.001])
   xihe        n=  901 strength 0.86 [0.72,1.00]  RMSE 0.114  (vs GLO12: strength +0.02 [-0.00,+0.07], RMSE -0.002 [-0.011,+0.009])
   glonet      n=  899 strength 0.83 [0.76,0.90]  RMSE 0.109  (vs GLO12: strength -0.00 [-0.08,+0.07], RMSE -0.008 [-0.020,+0.007])
   langya      n=  709 strength 0.84 [0.78,0.91]  RMSE 0.109  (vs GLO12: strength +0.01 [-0.08,+0.08], RMSE -0.008 [-0.019,+0.004])
   persistence n=  901 strength 0.81 [0.72,0.92]  RMSE 0.124  (vs GLO12: strength -0.02 [-0.10,+0.05], RMSE +0.007 [-0.003,+0.020])
-- cyclone: Argo mean -0.178 psu
   glo12       n= 1275 strength 0.89 [0.81,0.92]  RMSE 0.097
   wenhai      n= 1268 strength 0.89 [0.83,0.91]  RMSE 0.097  (vs GLO12: strength -0.00 [-0.01,+0.04], RMSE +0.001 [-0.005,+0.004])
   xihe        n= 1268 strength 0.83 [0.80,0.92]  RMSE 0.103  (vs GLO12: strength -0.06 [-0.11,+0.06], RMSE +0.006 [-0.008,+0.015])
   glonet      n= 1268 strength 0.82 [0.78,0.86]  RMSE 0.106  (vs GLO12: strength -0.07 [-0.09,+0.00], RMSE +0.009 [+0.002,+0.014])
   langya      n=  991 strength 0.90 [0.87,0.92]  RMSE 0.089  (vs GLO12: strength +0.01 [-0.02,+0.08], RMSE -0.008 [-0.014,-0.002])
   persistence n= 1268 strength 0.90 [0.86,0.92]  RMSE 0.102  (vs GLO12: strength +0.01 [-0.02,+0.07], RMSE +0.006 [-0.004,+0.014])
```
