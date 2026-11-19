"""S5b: fields for the steric consistency test. Every 4th weekly run of 2024 (13 runs), two valid days per run
(start+1 and start+7; LangYa start+1 and start+6 because it stops at 7 days), potential temperature, salinity and
zos from the surface to 560 m, cut to the box. Measured size ~0.65 GB per run for all five systems.
  data/poc2/steric/{system}_{YYYYMMDD}.npz   T, S (time, depth, lat, lon) int16, zos (time, lat, lon), times, depth, lat, lon
Re-running skips finished files.
  python scripts/poc/s5b_steric_extract.py data/poc2 4
  REGION=gs python scripts/poc/s5b_steric_extract.py data/poc2 4    (Gulf Stream -> data/poc2/steric_gs)
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import SYSTEMS, open_forecast, REGION
STERIC_DIR = "steric" if REGION == "ke" else f"steric_{REGION}"
from s5_extract import pack, T_SCALE, Z_SCALE

S_SCALE, S_OFFSET = 0.001, 30.0      # salinity stored as (S - 30) / 0.001
STARTS = pd.date_range("2024-01-03", "2024-12-31", freq="28D")


def run_one(out, system, start):
    f = f"{out}/{STERIC_DIR}/{system}_{start:%Y%m%d}.npz"
    if os.path.exists(f):
        return system, start, 0.0, "skip"
    t0 = time.time()
    ds = open_forecast(system, start, variables=("thetao", "so", "zos"))
    ds = ds.isel(time=[1, 6] if system == "langya" else [1, 7])
    get = lambda v: np.stack([ds[v].isel(time=k).load().values for k in range(ds.sizes["time"])])
    T, S, Z = get("thetao"), get("so"), get("zos")
    assert np.nanmax(S) < 30 + 32.767 * 1 and np.nanmin(S) > 30 - 32.767, (system, start)  # fits the int16 packing
    np.savez_compressed(f, T=pack(T, T_SCALE), S=pack(S - S_OFFSET, S_SCALE), zos=pack(Z, Z_SCALE),
                        times=pd.to_datetime(ds.time.values).normalize().values, depth=ds.depth.values,
                        lat=ds.latitude.values, lon=ds.longitude.values)
    return system, start, time.time() - t0, "ok"


def main(out, workers=4):
    os.makedirs(f"{out}/{STERIC_DIR}", exist_ok=True)
    jobs = [(s, st) for st in STARTS for s in SYSTEMS]

    def with_retry(job, tries=3):
        for t in range(tries):  # the S3 server and DNS drop now and then
            try:
                return run_one(out, *job)
            except Exception as e:
                if t == tries - 1:
                    return job[0], job[1], 0.0, f"failed: {type(e).__name__}: {e}"[:200]
                time.sleep(30)

    with ThreadPoolExecutor(int(workers)) as ex:
        for system, start, dt, status in ex.map(with_retry, jobs):
            print(f"{system},{start:%Y-%m-%d},{dt:.0f},{status}", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
