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
