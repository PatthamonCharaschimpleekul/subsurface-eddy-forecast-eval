"""Check which weekly OceanBench forecast runs exist for each system (HTTP HEAD on zarr metadata).

  python scripts/oceanbench_inventory.py data/pilot/oceanbench_run_inventory.csv
"""
import sys
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import requests

BASE = "https://s3.waw3-1.cloudferro.com/oceanbench-bucket"
STARTS = pd.date_range("2023-01-04", "2025-12-31", freq="7D")  # weekly run start dates (Wednesdays)


def store_url(system, start):
    d = start.strftime("%Y%m%d")
    if system == "glo12":  # GLO12 files are named by run date = start + 1 day
        return f"{BASE}/dev/additionnal-data/GLO12/glo12_rg_1d-m_fcst_R{(start + pd.Timedelta(days=1)):%Y%m%d}.zarr"
    return {
        "glo36v1": f"{BASE}/public/glo36v1/{d}.zarr",
        "wenhai": f"{BASE}/public/ml-forecast-outputs/wenhai/v2/{d}.zarr",
        "xihe": f"{BASE}/public/ml-forecast-outputs/xihe/{d}.zarr",
        "glonet": f"{BASE}/public/ml-forecast-outputs/glonet/{d}.zarr",
        "langya": f"{BASE}/public/ml-forecast-outputs/langya/v2/{d}.zarr",
        "persistence": f"{BASE}/public/baseline-forecasts/persistence/{d}.zarr",
    }[system]


def main(out):
    s = requests.Session()

    def ok(job):
        system, start = job
        try:
            return system, start, s.head(store_url(system, start) + "/.zmetadata", timeout=60).status_code == 200
        except requests.RequestException:
            return system, start, None

    systems = ["glo12", "wenhai", "xihe", "glonet", "glo36v1", "langya", "persistence"]
    with ThreadPoolExecutor(16) as ex:
        rows = list(ex.map(ok, [(n, st) for n in systems for st in STARTS]))
    df = pd.DataFrame(rows, columns=["system", "start", "available"])
    df.to_csv(out, index=False)
    print(df.assign(year=df.start.dt.year).pivot_table(index="system", columns="year", values="available", aggfunc="sum"))


if __name__ == "__main__":
    main(sys.argv[1])
