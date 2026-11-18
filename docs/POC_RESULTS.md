# POC results (13 weekly runs, 3 Jan - 27 Mar 2024, temperature only)

Data: 1,293 QC'd Argo profiles; 178 in anticyclones, 131 in cyclones (py-eddy-tracker, radius >= 50 km,
amplitude >= 5 cm). 472 in-eddy forecast-profile pairs per system at lead days 1-9. No significance testing.

## Pass checks

| Check | Result |
|---|---|
| Anticyclones warm, cyclones cold, largest at ~100-400 m | Pass after background removal: anticyclone +1.4 C at 180 m; cyclone -1.0 to -1.25 C at 200-400 m |
| Persistence error grows with lead | Pass: 0.72 C (day 1) to 0.93 C (day 9) |
| Climatology error flat with lead | Pass: 1.34-1.70 C, no trend |
| Outside-eddy anomaly near zero | Pass after background removal: 0.07-0.24 C (was +1.26 C at 100 m against WOA23 alone) |
| GLO12 RMSE in a plausible range | 0.89 C over 10-500 m in the Kuroshio Extension; not yet compared with OceanBench's own regional score |

## Method changes found by the POC

1. Anomaly reference = WOA23 + local background (median of outside-eddy profiles within 5 deg and +-15 days).
   2024 was much warmer than the 1991-2020 climatology; against WOA23 alone, cyclones looked warm at 100 m.
2. Forecast eddies are detected after block-averaging 1/12 deg sea level to 1/4 deg, the grid of the observed
   sea level. At 1/12 deg, py-eddy-tracker split eddies into many small ones.
3. S3 downloads now retry: the S3 server dropped one connection during the run.

## First look at the numbers (small sample, not conclusions)

- Every system, and persistence, has a weaker eddy core than Argo (composite figure). Persistence is the
  GLO12 lead-0 state, so part of the weakness is already in the initial state that all AI runs start from.
- Median strength ratio, anticyclones, lead days 7-9: GLO12 0.76, WenHai 0.76, XiHe 0.48, GLONET 0.52.
- Temperature RMSE of all systems is close to persistence over 1-9 days (0.67-1.12 C vs 0.69-1.03 C).
- Surface matching (S6): 33-61% of in-eddy pairs have a same-polarity forecast eddy nearby; median position
  error 42-56 km. Biased low by the 13-week sea-level reference (full run: 3-year reference).

## Cost (measured)

| System | Median time per run | Disk for 13 runs |
|---|---|---|
| GLO12 | 833 s | 55 MB |
| XiHe | 414 s | 49 MB |
| WenHai | 371 s | 16 MB |
| GLONET | 22 s | 6 MB |

Full run (157 runs x 4 systems, 4-8 parallel reads): roughly 15-25 h of download, about 1.5 GB on disk.

## Next

- Use the GLO12 lead-0 (initial state) error as a separate term, so AI-model error is measured on top of it.
- Add salinity; add block bootstrap; 3-year sea-level reference for S6.

## Diagnostics before the full run (scripts/poc/s7b_diagnostics.py, output in docs/poc/s7b_diagnostics.txt)

- Lead 0 (GLO12 initial state vs same-day Argo): strength ratio 0.74 (anticyclones), 0.63 (cyclones). The weak
  core is already in the initial state, before any model steps forward; eddy drift cannot explain it.
- By lead day the ratio is noisy (13-38 pairs per cell); no clean trend can be read from one season.
- Pairs whose forecast eddy centre is within 25 km: only 2-13 per cell, too few to test the displacement effect.
- Anticyclones, lead 7-9, block bootstrap by float (32 floats): GLO12 0.76 [0.53, 0.91], WenHai 0.76 [0.47, 0.89],
  XiHe 0.48 [0.16, 0.68], GLONET 0.52 [0.31, 0.74], persistence 0.73. Paired differences WenHai-XiHe +0.27
  [+0.09, +0.56], WenHai-GLONET +0.24 [+0.03, +0.40], GLO12-XiHe +0.27 [+0.11, +0.55], GLO12-GLONET +0.23
  [+0.08, +0.37]. One season, four comparisons, no multiple-testing correction: a signal to test, not a result.

## Check: is the weak core real or our measure? (scripts/poc/s7d_metric_checks.py)

The first measure (per-pair ratio at the depth of the largest observed anomaly, then the median) is unbiased for
noise alone (a synthetic perfect forecast plus 0.3-0.8 C noise scores 0.97-1.00), but it also penalises small
vertical or horizontal offsets of the core. Two measures without that penalty disagree with it:

| | per-pair (first) | band 100-400 m composite | band regression slope |
|---|---|---|---|
| GLO12 lead 0, anticyclones (n=18) | 0.74 | 0.89 | 0.92 |
| GLO12 lead 0, cyclones (n=21) | 0.63 | 0.98 | 1.01 |
| Persistence lead 1-9, anticyclones | 0.77 | 0.96 | 0.98 |
| Lead 7-9 anticyclone slope: GLO12 / WenHai / XiHe / GLONET | 0.76 / 0.76 / 0.48 / 0.52 | 0.64 / 0.70 / 0.64 / 0.58 | 0.65 / 0.73 / 0.75 / 0.71 |

Corrections to the earlier notes:
- "The initial state is 25-35% too weak" does not hold: with the band and slope measures the GLO12 initial state
  is within ~10% of Argo (small sample).
- "Persistence is weak too" came from the measure, not from the field.
- The two-group split (WenHai/GLO12 vs XiHe/GLONET) disappears with the slope measure (anticyclone differences
  -0.10 to +0.02, all intervals cross zero); for cyclones WenHai is the lowest. Not robust.
What survives: at lead 7-9 all forecasts score below persistence on the slope measure (about 0.65-0.75 vs 0.89 for
anticyclones), i.e. the forecast eddy signal decays relative to a frozen initial state. Intervals still overlap.
Decision for the full run: fix the primary measure in advance (band composite and slope), keep the per-pair
measure as a secondary diagnostic of core depth/shape.

# POC v2 (17 Nov 2026): re-run with all known risks handled
Supersedes the numbers above. Code: scripts/poc/s5_extract.py, s6_forecast_eddies.py, s7_eval.py.
Full report: docs/poc2/s7_eval_report.txt; table: docs/poc2/s7_eval_summary.csv; figure: docs/poc2/s7_eval_composites.png.

Risk handling
| Risk | Handling |
|---|---|
| Unequal information (GLO12 file starts a day after the AI initial state) | all systems scored at the same lead = days since own initial state |
| Persistence not the AI starting point | persistence = GLO12 nowcast of start-1, the AI initial state |
| Horizontal double penalty | second sampling at the same position relative to the system's own matching eddy (centre inside the observed radius; radius ratio capped 0.5-2) |
| Vertical double penalty / measure | primary = 100-400 m band composite ratio and slope; per-pair core ratio secondary; synthetic perfect forecast + 0.5 C noise gives 1.01 / 1.00 |
| Sea-level reference for forecast eddies | model SLA = zos - model period mean + observed period-mean SLA; method floor (lead 0) 23-25 km, 82-87% matched |
| Anomaly reference | three references reported; slope changes by <= ~0.1 |
| Multiple comparisons | block bootstrap by float, Holm; GLO12 compared unpaired (no common profile-lead pairs) |
| Re-downloads | full fields stored locally (1.8 GB for the POC) |

Results (13 runs, Jan-Mar 2024; band slope, lead 1-9)
- Anticyclones, point sampling: GLO12 0.87, WenHai 0.90, XiHe 0.88, GLONET 0.87, persistence 0.97. All three AI
  systems are below persistence (-0.07 to -0.10, Holm p <= 0.03); GLO12 too (-0.11, p = 0.04).
- Same, displacement-corrected: GLO12 0.98, WenHai 0.95, XiHe 0.96, GLONET 0.91, persistence 1.06. Only GLONET stays
  below persistence (-0.10, p = 0.01). Most of the point-sampling loss is eddy position, not strength.
- No AI system differs from GLO12 after Holm correction (anticyclones or cyclones, any lead group).
- Cyclones: no significant differences.
- Eddy counts per map: observed ~175; GLO12 165, WenHai 157, GLONET 129, XiHe 87. XiHe has a forecast eddy matching
  the observed one for 57% of in-eddy pairs (others 75-84%): XiHe misses eddies rather than weakening them.
- Temperature RMSE: GLO12 (0.97-1.56 C) is above persistence (0.94-1.30 C) at most leads.

Open risks: one season, small groups at lead 7-9 (20-70 pairs); point vs grid-cell representation not measured;
sea-level reference uses the 13-week period mean; GLONET's coarse vertical levels distort the top 100 m.

# POC v3 (18 Nov 2026): methods aligned with the literature
Report docs/poc3/s7_eval_report.txt, table docs/poc3/s7_eval_summary.csv, figure docs/poc3/s7_eval_composites.png.

Changes from v2, each taken from published practice
- Eddies detected on absolute sea level (observed DUACS ADT, model zos) with one shared detector, 1/4 deg grid,
  700 km high-pass, 2 mm step (Lombardi et al. 2026; AVISO META 4.0). No reference mean needed.
- Observed eddies from DUACS (Copernicus, multi-year L4), replacing NOAA blended SLA.
- HiRA neighbourhood verification (Crocker et al. 2020): 13 forecast points within 25 km as a pseudo-ensemble,
  CRPS of the 100-400 m band-mean temperature. Covers both double penalty and point-vs-grid representation.
- Roemmich-Gilson monthly Argo field tested as background and rejected: at anticyclone profiles it is +1.4-1.9 C
  vs +0.5-0.9 C outside, i.e. it keeps about half of each eddy. Kept as a sensitivity (column slope_ref_rg).
  Primary stays WOA23 + local outside-eddy Argo background.

Checks: observed anticyclones +1.97 C (max 200 m), cyclones -1.20 C (max 400 m); synthetic perfect forecast 1.00;
position method floor 25-27 km at lead 0. Observed ADT 189 eddies per map; GLO12 154, WenHai 138, GLONET 115,
XiHe 78 (fewer model eddies, as Lombardi et al. 2026 report for 1/4 deg models).

Results that hold in both v2 and v3
- Anticyclone strength (band slope, lead 1-9, point): GLO12 0.92, WenHai 0.92, XiHe 0.90, GLONET 0.88,
  persistence 0.97. After displacement correction only GLONET stays below persistence (-0.09, Holm p = 0.01).
- No AI system differs from GLO12 in anticyclone strength.
- XiHe misses eddies rather than weakening them (matched for 49% of in-eddy pairs; others 72-84%).
- No system beats persistence on HiRA CRPS in eddies within 9 days; for cyclones GLO12, WenHai and XiHe are worse
  than persistence (+0.09 to +0.11 C CRPS, intervals above zero).
Mixed, not robust: cyclone strength (GLONET higher than GLO12 at point sampling, +0.08, p = 0.01).
