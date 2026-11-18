"""S5 (v2): save every forecast field needed later, so the analysis can change without downloading again.
For each system and POC run: potential temperature (depth <= 560 m) and zos for all 10 output days, cut to the
box, stored as int16 (0.002 C / 0.0002 m steps). Also the GLO12 nowcast of the day before the run start, which is
the initial state the AI runs start from (used for persistence).
  data/poc2/fc/{system}_{YYYYMMDD}.npz   T (time, depth, lat, lon), zos (time, lat, lon), times, depth, lat, lon
  data/poc2/fc/nowcast_{YYYYMMDD}.npz    same, one time = run start - 1 day
Re-running skips finished files; timing per file goes to data/poc2/fc/timing.csv.

  python scripts/poc/s5_extract.py data/poc2 8
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, xarray as xr, fsspec
sys.path.insert(0, os.path.dirname(__file__))
from common import B, BOX, ZMAX_READ, POC_STARTS, SYSTEMS, open_forecast

T_SCALE, Z_SCALE, MISSING = 0.002, 0.0002, -32768


def pack(a, scale):
    q = np.clip(np.round(a / scale), -32767, 32767)
    q[~np.isfinite(a)] = MISSING  # after clipping, so missing stays distinguishable
    return q.astype("int16")


def unpack(q, scale):
    a = q.astype("float32") * scale
    a[q == MISSING] = np.nan
    return a


def open_nowcast(day):
    """GLO12 nowcast for `day`, from the weekly package of the Wednesday after it."""
    pkg = day + pd.Timedelta(days=(2 - day.weekday()) % 7 or 7)
    m = fsspec.get_mapper(f"{B}/dev/additionnal-data/GLO12/glo12_rg_1d-m_nwct_R{pkg:%Y%m%d}.zarr")
    ds = xr.merge([xr.open_zarr(m, group=v, consolidated=True)[[v]] for v in ("thetao", "zos")])
    ds = ds.sel(time=ds.time.dt.floor("D") == np.datetime64(day))
    assert ds.sizes["time"] == 1, (day, pkg)
    ds = ds.sel(latitude=slice(BOX["lat0"] - 0.5, BOX["lat1"] + 0.5), longitude=slice(BOX["lon0"] - 0.5, BOX["lon1"] + 0.5))
    return ds.sel(depth=slice(0, ZMAX_READ))


def save(f, ds):
    T = np.stack([ds.thetao.isel(time=k).load().values for k in range(ds.sizes["time"])])
    Z = np.stack([ds.zos.isel(time=k).load().values for k in range(ds.sizes["time"])])
    np.savez_compressed(f, T=pack(T, T_SCALE), zos=pack(Z, Z_SCALE), times=pd.to_datetime(ds.time.values).normalize().values,
                        depth=ds.depth.values, lat=ds.latitude.values, lon=ds.longitude.values)


LITE_DEPTH = (90.0, 460.0)  # covers the 100-400 m band with one level either side


def run_one(out, system, start, lite=False):
    """lite: keep only what s7 scores, to save download (measured ~0.53 instead of ~1.6 GB per weekly run):
    depths 90-460 m and lead 1-9 days from each system's own initial date (AI index 0-8, GLO12 index 1-9)."""
    f = f"{out}/fc/{system}_{start:%Y%m%d}.npz"
    if os.path.exists(f):
        return system, start, 0.0, "skip"
    t0 = time.time()
    ds = open_nowcast(start - pd.Timedelta(days=1)) if system == "nowcast" else open_forecast(system, start)
    if lite:
        ds = ds.sel(depth=slice(*LITE_DEPTH))
        if system != "nowcast":
            ds = ds.isel(time=slice(1, 10) if system == "glo12" else slice(0, 9))
    save(f, ds)
    return system, start, time.time() - t0, "ok"


def main(out, workers, year=None):
    os.makedirs(f"{out}/fc", exist_ok=True)
    starts = POC_STARTS if year is None else pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="W-WED")
    jobs = [(s, st) for st in starts for s in SYSTEMS + ["nowcast"]]
    lite = year is not None

    def with_retry(job, tries=3):
        for t in range(tries):  # the S3 server drops connections now and then
            try:
                return run_one(out, *job, lite=lite)
            except Exception as e:
                if t == tries - 1:
                    return job[0], job[1], 0.0, f"failed: {type(e).__name__}: {e}"[:200]
                time.sleep(30)

    log = open(f"{out}/fc/timing.csv", "a")
    with ThreadPoolExecutor(workers) as ex:
        for system, start, dt, status in ex.map(with_retry, jobs):
            line = f"{system},{start:%Y-%m-%d},{dt:.0f},{status}"
            print(line, flush=True); log.write(line + "\n"); log.flush()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8, int(sys.argv[3]) if len(sys.argv) > 3 else None)
