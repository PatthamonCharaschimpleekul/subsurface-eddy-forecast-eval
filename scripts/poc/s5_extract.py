"""S5: for each system and POC run, read the box once per lead day, interpolate potential temperature to every
QC'd Argo profile valid that day (bilinear in space, linear in depth to DEPTHS), and keep the zos map.
Lead 0 is read for GLO12 only (it is the persistence baseline).  Output per (system, run):
  data/poc/fc/{system}_{YYYYMMDD}.npz  with keys, lead, T (n x depths), zos maps (lead, lat, lon), lat, lon
Re-running skips finished files.  Timing per run goes to data/poc/fc/timing.csv.

  python scripts/poc/s5_extract.py data/poc 8
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS, POC_STARTS, SYSTEMS, LEADS, open_forecast, to_depths


def load_profiles(out):
    z = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)
    meta = pd.DataFrame.from_records(z["meta"])
    meta["day"] = pd.to_datetime(meta.time).dt.tz_localize(None).dt.normalize()
    return meta


def run_one(out, meta, system, start):
    f = f"{out}/fc/{system}_{start:%Y%m%d}.npz"
    if os.path.exists(f):
        return system, start, 0.0, "skip"
    t0 = time.time()
    ds = open_forecast(system, start)
    leads = ([0] if system == "glo12" else []) + list(LEADS)
    keys, lead_col, T, zos = [], [], [], {}
    for k in leads:
        day = start + pd.Timedelta(days=k)
        prof = meta[meta.day == day]
        snap = ds.isel(time=k).load()
        zos[k] = snap.zos.values.astype("float32")
        if len(prof) == 0:
            continue
        pts = snap.thetao.interp(latitude=xr.DataArray(prof.latitude.values, dims="p"),
                                 longitude=xr.DataArray(prof.longitude.values, dims="p"))
        zf = snap.depth.values
        for j in range(len(prof)):
            T.append(to_depths(zf, pts.values[:, j]))
            keys.append((int(prof.platform_number.values[j]), int(prof.cycle_number.values[j])))
            lead_col.append(k)
    np.savez_compressed(f, keys=np.array(keys, dtype="int64").reshape(-1, 2), lead=np.array(lead_col), T=np.array(T).reshape(-1, len(DEPTHS)),
                        zos_leads=np.array(sorted(zos)), zos=np.stack([zos[k] for k in sorted(zos)]),
                        lat=ds.latitude.values, lon=ds.longitude.values)
    return system, start, time.time() - t0, "ok"


def main(out, workers):
    os.makedirs(f"{out}/fc", exist_ok=True)
    meta = load_profiles(out)
    jobs = [(s, st) for st in POC_STARTS for s in SYSTEMS]
    log = open(f"{out}/fc/timing.csv", "a")
    def with_retry(job, tries=3):
        for t in range(tries):  # the S3 server drops connections now and then
            try:
                return run_one(out, meta, *job)
            except Exception as e:
                if t == tries - 1:
                    return job[0], job[1], 0.0, f"failed: {type(e).__name__}"
                time.sleep(30)

    with ThreadPoolExecutor(workers) as ex:
        for system, start, dt, status in ex.map(with_retry, jobs):
            line = f"{system},{start:%Y-%m-%d},{dt:.0f},{status}"
            print(line, flush=True); log.write(line + "\n"); log.flush()


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8)
