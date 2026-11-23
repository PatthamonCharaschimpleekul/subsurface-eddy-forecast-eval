# Subsurface structure of forecast eddies

How well do AI and physics-based ocean forecasts reproduce the observed subsurface structure of mesoscale eddies
over 1-10 day lead times? Kuroshio Extension (25-45N, 130-170E), 0-500 m, Argo profiles inside satellite-detected
eddies as truth (composite method: profiles are pooled in eddy coordinates and compared with the forecasts at the
same places and times). Target: AGU (GRL or JGR: Oceans).

- Plan and proposal: `docs/proposals/` (PDFs), `docs/PIPELINE.md`, `docs/POC_PLAN.md`
- Results: `docs/POC_RESULTS.md` (Jan-Mar 2024), `docs/RESULTS_2024.md` (full year 2024)
- Scripts: `scripts/` (pilot), `scripts/poc/` (pipeline S2-S7)
- Data (not in git): `data/`

## Status

Update this table whenever a results doc is written. ⬜ not started · 🟡 in progress · ✅ done

| Stage | Step / script | Status | Latest |
|---|---|---|---|
| Plan | proposal, research plan, `docs/PIPELINE.md` | ✅ advisor approved ("ok, you can have a try") | 2026-11-16 · [proposals](docs/proposals/) |
| Pilot | `scripts/*.py`: data inventory, Argo-in-eddy counts 2023-2025 | ✅ 18,482 profiles, 4,329 in eddies; OceanBench 157/157 runs | 2026-11-16 · [below](#pilot-results-2023-2025) |
| POC | S2-S7 on 13 runs (Jan-Mar 2024), v1 → v3 | ✅ method fixed: band/slope measure, equal-information leads, displacement correction, ADT detection, HiRA CRPS | 2026-11-18 · [POC_RESULTS](docs/POC_RESULTS.md) |
| S2 Argo | `s2_argo_profiles.py`, `merge_argo.py` | ✅ 2024: 6,074 QC'd profiles · ⬜ 2023, 2025 | 2026-11-18 |
| S3 Observed eddies | `s3_obs_eddies.py` (DUACS ADT) | ✅ 2024: 749 profiles in anticyclones, 1,092 in cyclones · ⬜ 2023, 2025 | 2026-11-18 |
| S4 Climatology | `s4_woa.py` (WOA23) | ✅ 12 months | 2026-11-18 |
| S5 Forecasts | `s5_extract.py` (GLO12, WenHai, XiHe, GLONET, LangYa, nowcast) | ✅ 2024 temperature, 52 runs (Apr-Dec stored 90-460 m), LangYa added · ⬜ 2023, 2025 (~28 GB each) · ⬜ salinity (~20 GB for 2024) | 2026-11-18 |
| S6 Forecast eddies | `s6_forecast_eddies.py` | ✅ 2024 | 2026-11-18 |
| S7 Evaluation | `s7_eval.py`: strength, CRPS, RMSE | ✅ 2024 temperature | 2026-11-18 · [RESULTS_2024](docs/RESULTS_2024.md) |
| S7 Robustness | `s7e_cluster_ci.py`, `s7f_leave_month_out.py` | ✅ headline results hold under 3 bootstrap units and leave-one-month-out | 2026-11-18 · [RESULTS_2024](docs/RESULTS_2024.md#robustness-of-the-slope-differences-s7e_cluster_cipy-s7f_leave_month_outpy) |
| S7 Structure | `s7g_structure.py`: core depth, surface vs subsurface | ✅ 2024 temperature | 2026-11-18 · [RESULTS_2024](docs/RESULTS_2024.md#structure-surface-vs-subsurface-rmse-s7g_structurepy-docsfull2024s7g_) |
| S7 Example section | `s7h_example_section.py` (proposal figure 4) | ✅ working version | 2026-11-18 · [figures](docs/full2024/) |
| S7 Win rate | `s7i_win_rate.py`: how often each forecast beats persistence / is closest | ✅ 2024 temperature | 2026-11-18 · [RESULTS_2024](docs/RESULTS_2024.md#win-rate-s7i_win_ratepy-how-often-is-a-forecast-closer-to-argo-than-persistence) |
| S7 SSH-heat coupling | `s7j_ssh_heat.py`, `s7k_r2_diff.py`: heat per cm SSH, error coupling, eddy heat content | ✅ 2024 temperature | 2026-11-18 · [RESULTS_2024](docs/RESULTS_2024.md#sea-level-vs-subsurface-heat-and-eddy-heat-content-s7j_ssh_heatpy-s7k_r2_diffpy) |
| S7 Steric test | `s5b_steric_extract.py`, `s7n_steric.py`: each forecast's SSH vs its own T,S steric height | ✅ 13 runs, day 1 and 7 (~8.5 GB) | 2026-11-19 · [RESULTS_2024](docs/RESULTS_2024.md#steric-consistency-test-s5b_steric_extractpy-s7n_stericpy-2026-11-19) |
| S7 Steric test, Gulf Stream | `REGION=gs s5b_steric_extract.py`, `s7n_steric.py data/poc2 steric_gs` | ✅ same 13 runs (~1 GB); drift of XiHe/GLONET replicates | 2026-11-19 · [RESULTS_2024](docs/RESULTS_2024.md) |
| S7 Salinity pilot | `s7o_salinity.py`: forecast S vs Argo on the steric runs (no extra download) | ✅ 40 AC / 70 C profiles; pilot only | 2026-11-19 · [RESULTS_2024](docs/RESULTS_2024.md) |
| S7 Surface vs subsurface ranking | `s7q_surface_vs_subsurface.py`: rank 5 systems by 4 surface and 4 subsurface scores on identical pairs | ✅ agree over all eddies (tau +0.67), differ per eddy type | 2026-11-23 · [RESULTS_2024](docs/RESULTS_2024.md) |
| Advisor update | short summary of 2024 results | skipped (user decision, 2026-11-18) | |
| Replication | 2023 and 2025 (about 28 GB per year) | ⬜ only if 2024 temperature results are OK | |
| Salinity | forecast S + Argo S | ⬜ after 2024 temperature | |
| Paper | `s8_figures.py`, `docs/manuscript/make_manuscript.py` | 🟡 draft manuscript from 2024 temperature | 2026-11-18 · [PDF](docs/manuscript/Manuscript_Subsurface_Eddies_2024.pdf) |

**Current results (2024, temperature):** XiHe cyclones too weak (strength 0.74, -0.13 vs GLO12 and persistence);
WenHai keeps anticyclones better than persistence at lead 7-9 days; LangYa behaves like GLO12; WenHai beats persistence in 55-60% of in-eddy cases, GLONET loses in ~58%; no system makes eddies shallower; AI systems keep the mean SSH-heat relation but their subsurface errors are less tied to their surface errors than in GLO12; surface
amplitude and RMSE do not predict subsurface eddy strength. Details: [RESULTS_2024](docs/RESULTS_2024.md).

## Setup

Python 3.10 (py-eddy-tracker 3.6.1 needs numpy < 1.23 and matplotlib 3.5.x; newer matplotlib silently finds
almost no eddies).

```bash
py -3.10 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

`requirements.lock.txt` has the exact versions of a working environment.

## Reproduce 2024

DUACS ADT needs a Copernicus Marine account (files in `data/obs/`). Re-runs skip finished downloads.

```bash
.venv/Scripts/python scripts/poc/s5_extract.py data/poc2 4 2024
.venv/Scripts/python scripts/poc/s3_obs_eddies.py data/poc2 data/obs/duacs_my_2024q1.nc data/obs/duacs_my_2024rest.nc
.venv/Scripts/python scripts/poc/s6_forecast_eddies.py data/poc2
.venv/Scripts/python scripts/poc/s7_eval.py data/poc2 data/poc2/obs_eddy_class.csv data/obs/rg
.venv/Scripts/python scripts/poc/s7e_cluster_ci.py data/poc2 data/poc2/obs_eddy_class.csv
.venv/Scripts/python scripts/poc/s7f_leave_month_out.py data/poc2
.venv/Scripts/python scripts/poc/s7g_structure.py data/poc2
```

## Reproduce the pilot

```bash
.venv/Scripts/python scripts/fetch_obs.py data/pilot 2023 2024 2025
.venv/Scripts/python scripts/oceanbench_inventory.py data/pilot/oceanbench_run_inventory.csv
.venv/Scripts/python scripts/count_argo_in_eddies.py data/pilot 2024
.venv/Scripts/python scripts/pet_classify.py data/pilot 2024
```

`count_argo_in_eddies.py` (simplified detector) needs `argo_Y_eddy_class.csv`, which it writes; `pet_classify.py`
reads that file, so run the simplified count first for each year.

## Pilot results (2023-2025)

py-eddy-tracker on NOAA blended SLA, Argo QC applied.

| | Count |
|---|---|
| Argo profiles in the box | 18,482 |
| Inside eddies (radius >= 50 km, amplitude >= 5 cm), good T at ~500 m | 4,329 (1,919 anticyclonic, 2,410 cyclonic; 234 floats) |
| Forecast-profile pairs, lead days 1-9 | 5,491 (563-712 per lead day) |

Forecasts: OceanBench public archive, weekly runs 4 Jan 2023 - 31 Dec 2025, complete (157/157) for GLO12, WenHai,
XiHe and GLONET.
