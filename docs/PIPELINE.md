# Pipeline (draft)

Question: how well do AI and physics-based ocean forecasts reproduce the observed subsurface structure of mesoscale
eddies over 1-10 day lead times? Region 25-45N, 130-170E (Kuroshio Extension), 2023-2025, 0-500 m.

```mermaid
flowchart LR
  A[S1 Argo positions + QC] --> C[S3 observed eddies<br/>py-eddy-tracker on daily SLA]
  B[S1 daily SLA<br/>NOAA or DUACS] --> C
  C --> D[S2 full Argo T/S profiles<br/>in-eddy + control]
  D --> E[S4 anomalies vs WOA23]
  F[S0 OceanBench run inventory] --> G[S5 forecast extraction<br/>T/S at profiles, zos maps]
  G --> E
  G --> H[S6 forecast eddies + matching<br/>position error]
  C --> H
  E --> I[S7 metrics + baselines]
  H --> I
  I --> J[S8 block bootstrap] --> K[S9 figures]
```

| Stage | What | Output | Status |
|---|---|---|---|
| S0 | Check every weekly run of every system | `oceanbench_run_inventory.csv` | done (`scripts/oceanbench_inventory.py`) |
| S1 | Argo positions and QC flags; NOAA daily SLA | `argo_Y_*.csv`, `sla_Y_MM.nc` | done (`scripts/fetch_obs.py`); DUACS optional (see below) |
| S2 | Full Argo T/S profiles for in-eddy and control profiles; adjusted values in A/D mode, QC 1-2 only; interpolate to 0-500 m every 10 m | profile table | to write |
| S3 | py-eddy-tracker on daily SLA; per profile: eddy type, radius, amplitude, distance to centre / radius | `argo_Y_eddy_class_pet.csv` | done for type/radius/amplitude; centre distance to add |
| S4 | WOA23 monthly 0.25° climatology; T/S anomalies for observations and forecasts | anomaly profiles | to write |
| S5 | For each system, run and lead 1-9: T/S columns at each profile (bilinear in space, linear in depth, common depths 0-500 m) and the regional zos map | columns table, zos maps | to write (read tested: one lead, 22 levels, Kuroshio box = 10 MB, ~40 s) |
| S6 | py-eddy-tracker on forecast zos minus that system's own 3-year mean; match to the observed eddy that holds the profile | forecast eddy, position error | to write |
| S7 | Strength ratio at the observed core depth, core-depth error, anomaly-profile RMSE; by eddy type, lead, depth | metrics table | to write |
| S8 | Block bootstrap by float, 95% intervals, two-sided differences between systems | intervals | to write |
| S9 | Composite profiles, ratio vs lead, surface vs subsurface error, example eddy | figures | to write |

Rules that hold in every stage
- Lead day 0 is never scored (it is the GLO12 nowcast, which already contains Argo).
- Only Argo measured after the run start is used as truth for that run.
- Forecasts are interpolated to observations, never the reverse.
- Each system is compared on the depths it has; the common range is 0-541 m.

Systems: GLO12 (physics), WenHai, XiHe, GLONET (AI), all 157 weekly runs 2023-2025. Optional: GLO36V1 (2023 only),
LangYa (2024 only).

Baselines (S7)
- Persistence: the GLO12 lead-0 field held fixed for all leads (OceanBench's own persistence files exist for 2024 only).
- Climatology: zero anomaly (WOA23), the no-information forecast.
- GLO12: the physics system that all AI runs start from, so AI-minus-GLO12 differences come from the forecast model, not the initial state.

DUACS option: a Copernicus Marine login is already stored on this machine (`~/.copernicusmarine`) and the
`copernicusmarine` tool (2.5.1) is installed in `D:\vscode\Marine\venv`. Switching S1 to DUACS uses that stored login;
it needs your go-ahead.
