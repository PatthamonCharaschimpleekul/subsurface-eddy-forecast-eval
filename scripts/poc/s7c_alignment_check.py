"""S7c: are forecasts and Argo lined up correctly in time and space?
Reads one depth level (~150 m) straight from the forecast stores (independent of S5) for 3 runs, leads 0-5,
and compares with Argo at the same level:
  time:  for a profile on day d, RMSE against the forecast valid on d-2..d+2  -> must be smallest near 0
  space: RMSE with the forecast sampled 0.5 deg north/south/east/west -> must be smallest unshifted
  S5:    the value S5 stored for the same profile and lead must equal this independent read

  python scripts/poc/s7c_alignment_check.py data/poc
"""
import os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS, open_forecast
from common import load_profiles

LEVEL = 150.0
RUNS = [pd.Timestamp(d) for d in ("2024-01-17", "2024-02-14", "2024-03-13")]


def main(out):
    meta = load_profiles(out).reset_index(drop=True)
    Tobs = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)["T"][:, int(np.argmin(abs(DEPTHS - LEVEL)))]
    for system in ["glo12", "xihe", "glonet"]:
        res_t, res_s, s5_diff = {}, {}, []
        for start in RUNS:
            ds = open_forecast(system, start, variables=("thetao",))
            lev = ds.thetao.sel(depth=LEVEL, method="nearest").isel(time=slice(0, 6)).load()
            stored = np.load(f"{out}/fc/{system}_{start:%Y%m%d}.npz")
            for k in range(1, 5):
                day = start + pd.Timedelta(days=k)
                prof = meta[meta.day == day]
                if len(prof) == 0:
                    continue
                o = Tobs[prof.index]
                pt = lambda la, lo, kk: lev.isel(time=kk).interp(latitude=xr.DataArray(la, dims="p"), longitude=xr.DataArray(lo, dims="p")).values
                for off in (-1, 0, 1):
                    f = pt(prof.latitude.values, prof.longitude.values, k + off)
                    res_t.setdefault(off, []).extend(f - o)
                for name, dla, dlo in [("0", 0, 0), ("N", .5, 0), ("S", -.5, 0), ("E", 0, .5), ("W", 0, -.5)]:
                    f = pt(prof.latitude.values + dla, prof.longitude.values + dlo, k)
                    res_s.setdefault(name, []).extend(f - o)
                # independent read vs what S5 stored (S5 interpolates in depth; compare at the nearest stored depth)
                f0 = pt(prof.latitude.values, prof.longitude.values, k)
                for j, (p, c) in enumerate(zip(prof.platform_number, prof.cycle_number)):
                    hit = np.flatnonzero((stored["keys"][:, 0] == p) & (stored["keys"][:, 1] == c) & (stored["lead"] == k))
                    if len(hit):
                        zf = float(lev.depth)
                        s5_val = np.interp(zf, DEPTHS, stored["T"][hit[0]])
                        s5_diff.append(s5_val - f0[j])
        rm = lambda v: float(np.sqrt(np.nanmean(np.square(v))))
        print(f"{system:7s} time offset (day) -> RMSE at {LEVEL:.0f} m:", {k: round(rm(v), 3) for k, v in sorted(res_t.items())})
        print(f"{'':7s} space shift 0.5 deg -> RMSE:", {k: round(rm(v), 3) for k, v in res_s.items()})
        print(f"{'':7s} S5 stored minus independent read: max |diff| = {np.nanmax(np.abs(s5_diff)):.3f} C over {len(s5_diff)} values")


if __name__ == "__main__":
    main(sys.argv[1])
