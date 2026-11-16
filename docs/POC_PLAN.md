# Proof of concept (small run)

Goal: run S2-S7 end to end on a small slice, measure cost, and check that the numbers make physical sense before
the 3-year run.

Scope
- Period: 13 weekly runs, 3 Jan - 27 Mar 2024.
- Systems: GLO12, WenHai, XiHe, GLONET.
- Data: 1,383 Argo profiles in the box; 321 inside strong eddies (182 anticyclonic, 139 cyclonic); 376
  forecast-profile pairs at lead days 1-9 (from the py-eddy-tracker pilot).
- Variables: temperature first; salinity once temperature works.

Steps
1. Download full T/S for the 1,383 profiles (S2); apply QC; interpolate to 0-500 m.
2. Download the WOA23 Jan-Mar climatology for the box (S4).
3. Extract the 4 systems x 13 runs x 9 leads at the profile points and the zos maps (S5); log time and size per run.
4. Detect forecast eddies on zos for those runs and match them (S6).
5. Compute the three measures and the two baselines (S7); no bootstrap yet.

Pass checks (all must hold before the full run)
- Observed composites: anticyclones warm, cyclones cold, anomaly largest at roughly 100-400 m.
- Persistence error grows with lead day; climatology error does not depend on lead.
- GLO12 temperature RMSE at Argo is in the range OceanBench reports for its Class-4 scores.
- Outside-eddy anomalies average near zero.
- Cost per run measured, so the 157-run total (time and disk) can be stated before starting it.

Expected cost (estimate, to be measured): reading one lead of one variable for the box takes about 40 s, so
4 systems x 13 runs x 9 leads x 2 variables is about 2.5 h if read one at a time, well under 1 h with parallel reads.
Stored output is small (columns at profiles plus 2-D zos maps, a few hundred MB).

Not a goal of the POC: statistical significance (376 pairs over 9 leads is too few), salinity results, GLO36V1, LangYa.
