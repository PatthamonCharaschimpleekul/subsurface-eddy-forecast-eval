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
| WenHai - persistence, anticyclone, 7-9, shifted (+0.09) | 0.03 | 0.04 | 0.01 | +0.06 to +0.11 | **robust** |
| GLONET - persistence, cyclone, all, point (-0.08) | 0.03 | <0.01 | <0.01 | -0.10 to -0.07 | robust, small |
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
| Core-depth error | not reported | data exist (only 100-450 m for lite runs, so cores above 100 m are out of reach) |
| Depth 0-500 m | scored 100-450 m | lite download; anticyclone core at 220 m, cyclone at 350 m are inside |
| Surface vs subsurface error for the same eddies (figure 3, by-product) | not done | data exist (zos amplitude, centre error, band slope) |
| LangYa (2024) | not included | it covers 2024; adds one more AI system at extra download |
| GLO36V1 | not included | 2023 only; needs 2023 |
| META3 cross-check of eddy counts | not done | optional |
| Reproduce OceanBench Class-4 RMSE (step 6 check) | not done | sanity check, cheap with existing pairs |
| Leave-one-month-out (step 8 check) | done for headline results | all signs kept |
| Example eddy cross-section (figure 4) | not done | |

Competing expectations: (a) "AI weaker/shallower than physics" holds for XiHe cyclones only; (b) "no systematic
difference" holds for WenHai and GLONET vs GLO12 in anticyclones. Depth (shallower) is untested until core-depth
error is added.
