"""S5c: full-column temperature and salinity (0-560 m, all output days) for the 2024 runs, for full-depth T, S and
potential-density composites. One file per system, run and variable:
  data/poc2/fc_full/{system}_{YYYYMMDD}_{T|S}.npz   T or S (time, depth, lat, lon) int16, times, depth, lat, lon
  system = glo12, wenhai, xihe, glonet, langya, or nowcast (GLO12 nowcast of start - 1, for persistence)
Temperature is skipped when data/poc2/fc already holds that run at full depth (the 13 January-March runs).
Re-running skips finished files, so the download can be stopped (Ctrl+C) and resumed at any time.
Progress: data/poc2/fc_full/log.csv (system, run, variable, seconds, status).

  python scripts/poc/s5c_full_extract.py data/poc2 4                 all 52 runs, T and S     (~120 GB, estimate)
  python scripts/poc/s5c_full_extract.py data/poc2 4 --every 2       every second week        (~60 GB)
  python scripts/poc/s5c_full_extract.py data/poc2 4 --t-only        temperature only         (~40 GB)
  python scripts/poc/s5c_full_extract.py data/poc2 4 --dry-run       list what would be downloaded, no download
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, xarray as xr, fsspec
sys.path.insert(0, os.path.dirname(__file__))
from common import B, BOX, ZMAX_READ, SYSTEMS, open_forecast
from s5_extract import pack, T_SCALE
from s5b_steric_extract import S_SCALE, S_OFFSET

VAR = {"T": "thetao", "S": "so"}


def open_nowcast(day, var):
    """GLO12 nowcast for `day` (one variable), from the weekly package of the Wednesday after it (as s5_extract)."""
    pkg = day + pd.Timedelta(days=(2 - day.weekday()) % 7 or 7)
    m = fsspec.get_mapper(f"{B}/dev/additionnal-data/GLO12/glo12_rg_1d-m_nwct_R{pkg:%Y%m%d}.zarr")
    ds = xr.open_zarr(m, group=var, consolidated=True)[[var]]
    ds = ds.sel(time=ds.time.dt.floor("D") == np.datetime64(day))
    assert ds.sizes["time"] == 1, (day, pkg)
    ds = ds.sel(latitude=slice(BOX["lat0"] - 0.5, BOX["lat1"] + 0.5), longitude=slice(BOX["lon0"] - 0.5, BOX["lon1"] + 0.5))
    return ds.sel(depth=slice(0, ZMAX_READ))


def have_full_T(out, system, start):
    f = f"{out}/fc/{system}_{start:%Y%m%d}.npz"
    return os.path.exists(f) and float(np.load(f)["depth"].min()) < 1.0


def run_one(out, system, start, v):
    f = f"{out}/fc_full/{system}_{start:%Y%m%d}_{v}.npz"
    if os.path.exists(f):
        return "skip"
    var = VAR[v]
    ds = open_nowcast(start - pd.Timedelta(days=1), var) if system == "nowcast" else open_forecast(system, start, variables=(var,))
    a = np.stack([ds[var].isel(time=k).load().values for k in range(ds.sizes["time"])])
    q = pack(a, T_SCALE) if v == "T" else pack(a - S_OFFSET, S_SCALE)
    np.savez_compressed(f + ".part.npz", **{v: q}, times=pd.to_datetime(ds.time.values).normalize().values,
                        depth=ds.depth.values, lat=ds.latitude.values, lon=ds.longitude.values)
    os.replace(f + ".part.npz", f)   # a stopped download never leaves a half-written file under the final name
    return "ok"


def main(out, workers=4, *flags):
    every = int(flags[flags.index("--every") + 1]) if "--every" in flags else 1
    variables = ["T"] if "--t-only" in flags else ["T", "S"]
    starts = pd.date_range("2024-01-01", "2024-12-31", freq="W-WED")[::every]
    jobs = [(s, st, v) for st in starts for s in SYSTEMS + ["nowcast"] for v in variables
            if not (v == "T" and have_full_T(out, s, st))]
    print(f"{len(starts)} runs, {len(jobs)} files to fetch ({', '.join(variables)})", flush=True)
    if "--dry-run" in flags:
        for j in jobs[:12]:
            print(f"  {j[0]} {j[1]:%Y-%m-%d} {j[2]}")
        return
    os.makedirs(f"{out}/fc_full", exist_ok=True)

    def with_retry(job, tries=3):
        t0 = time.time()
        for t in range(tries):  # the S3 server and DNS drop now and then
            try:
                return job, time.time() - t0, run_one(out, *job)
            except Exception as e:
                if t == tries - 1:
                    return job, time.time() - t0, f"failed: {type(e).__name__}: {e}"[:200]
                time.sleep(30)

    log = open(f"{out}/fc_full/log.csv", "a")
    with ThreadPoolExecutor(int(workers)) as ex:
        for k, ((s, st, v), dt, status) in enumerate(ex.map(with_retry, jobs), 1):
            line = f"{s},{st:%Y-%m-%d},{v},{dt:.0f},{status}"
            print(f"[{k}/{len(jobs)}] {line}", flush=True); log.write(line + "\n"); log.flush()


if __name__ == "__main__":
    main(*sys.argv[1:])
