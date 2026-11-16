# Subsurface structure of forecast eddies

How well do AI and physics-based ocean forecasts reproduce the observed subsurface structure of mesoscale eddies
over 1-10 day lead times? Kuroshio Extension (25-45N, 130-170E), 2023-2025, 0-500 m, Argo profiles inside
satellite-detected eddies as truth. Target: AGU (GRL or JGR: Oceans).

- Plan and proposal: `docs/proposals/` (PDFs), `docs/PIPELINE.md`, `docs/POC_PLAN.md`
- Scripts: `scripts/`
- Data (not in git): `data/`

## Setup

Python 3.10 (py-eddy-tracker 3.6.1 needs numpy < 1.23 and matplotlib 3.5.x; newer matplotlib silently finds
almost no eddies).

```bash
py -3.10 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

`requirements.lock.txt` has the exact versions of a working environment.

## Reproduce the pilot

```bash
.venv/Scripts/python scripts/fetch_obs.py data/pilot 2023 2024 2025
.venv/Scripts/python scripts/oceanbench_inventory.py data/pilot/oceanbench_run_inventory.csv
.venv/Scripts/python scripts/count_argo_in_eddies.py data/pilot 2024
.venv/Scripts/python scripts/pet_classify.py data/pilot 2024
```

`count_argo_in_eddies.py` (simplified detector) needs `argo_Y_eddy_class.csv`, which it writes; `pet_classify.py`
reads that file, so run the simplified count first for each year.

## Pilot results (2023-2025, py-eddy-tracker on NOAA blended SLA, Argo QC applied)

| | Count |
|---|---|
| Argo profiles in the box | 18,482 |
| Inside eddies (radius >= 50 km, amplitude >= 5 cm), good T at ~500 m | 4,329 (1,919 anticyclonic, 2,410 cyclonic; 234 floats) |
| Forecast-profile pairs, lead days 1-9 | 5,491 (563-712 per lead day) |

Forecasts: OceanBench public archive, weekly runs 4 Jan 2023 - 31 Dec 2025, complete (157/157) for GLO12, WenHai,
XiHe and GLONET.
