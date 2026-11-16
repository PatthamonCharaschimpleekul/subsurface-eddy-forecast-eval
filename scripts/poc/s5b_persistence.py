"""S5b: persistence baseline = the GLO12 lead-0 field held fixed, interpolated to every profile valid at
lead days 1-9 of that run.  Output: data/poc/fc/persistence_{YYYYMMDD}.npz (same layout as S5, no zos).

  python scripts/poc/s5b_persistence.py data/poc 4
"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS, POC_STARTS, LEADS, open_forecast, to_depths
from s5_extract import load_profiles


def run_one(out, meta, start):
    f = f"{out}/fc/persistence_{start:%Y%m%d}.npz"
    if os.path.exists(f):
        return start, "skip"
    snap = open_forecast("glo12", start, variables=("thetao",)).isel(time=0).load()
    prof = meta[(meta.day >= start + pd.Timedelta(days=1)) & (meta.day <= start + pd.Timedelta(days=max(LEADS)))]
    pts = snap.thetao.interp(latitude=xr.DataArray(prof.latitude.values, dims="p"),
                             longitude=xr.DataArray(prof.longitude.values, dims="p"))
    T = np.array([to_depths(snap.depth.values, pts.values[:, j]) for j in range(len(prof))])
    np.savez_compressed(f, keys=prof[["platform_number", "cycle_number"]].to_numpy("int64"),
                        lead=((prof.day - start).dt.days).to_numpy(), T=T)
    return start, "ok"


def main(out, workers):
    meta = load_profiles(out)
    with ThreadPoolExecutor(workers) as ex:
        for r in ex.map(lambda s: run_one(out, meta, s), POC_STARTS):
            print(*r, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
