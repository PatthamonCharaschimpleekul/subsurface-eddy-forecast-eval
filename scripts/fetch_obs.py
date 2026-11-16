"""Download the open observation inputs used by the pilot (no login needed).

  python scripts/fetch_obs.py data/pilot 2023 2024 2025

Per year, writes into OUTDIR:
  argo_Y_kuroshio.csv  profile positions/times (one row per profile, from the 0-10 dbar sample)
  argo_Y_deep500.csv   profiles with a measurement at 500-520 dbar
  argo_Y_profqc.csv    position/time/profile QC flags
  argo_Y_qc500.csv     pressure/temperature/salinity QC flags at 495-520 dbar
  sla_Y_MM.nc          NOAA CoastWatch blended daily sea level anomaly, box padded by 2 degrees
Existing files are skipped, so the script can be re-run after an interruption.
"""
import os, sys
import requests

BOX = dict(lat0=25, lat1=45, lon0=130, lon1=170)
ARGO = "https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv"
SLA = "https://coastwatch.noaa.gov/erddap/griddap/noaacwBLENDEDsshDaily.nc?sla"

ARGO_QUERIES = {
    "kuroshio": ("platform_number,cycle_number,time,latitude,longitude", "&pres<=10"),
    "deep500": ("platform_number,cycle_number", "&pres>=500&pres<=520"),
    "profqc": ("platform_number,cycle_number,position_qc,time_qc,profile_temp_qc,profile_psal_qc,data_mode", "&pres<=10"),
    "qc500": ("platform_number,cycle_number,pres_qc,temp_qc,temp_adjusted_qc,psal_qc,psal_adjusted_qc,data_mode", "&pres>=495&pres<=520"),
}


def get(url, path, binary=False):
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return
    r = requests.get(url, timeout=900)
    r.raise_for_status()  # a failed request must not leave a file that looks complete
    with open(path, "wb" if binary else "w") as f:
        f.write(r.content if binary else r.text)
    print(path, len(r.content))


def main(outdir, years):
    os.makedirs(outdir, exist_ok=True)
    b = BOX
    box = f"&latitude>={b['lat0']}&latitude<={b['lat1']}&longitude>={b['lon0']}&longitude<={b['lon1']}"
    for y in years:
        tw = f"&time>={y}-01-01T00:00:00Z&time<{y + 1}-01-01T00:00:00Z"
        for tag, (cols, extra) in ARGO_QUERIES.items():
            get(f"{ARGO}?{cols}{box}{tw}{extra}&distinct()", f"{outdir}/argo_{y}_{tag}.csv")
        for m in range(1, 13):
            t0 = f"{y}-{m:02d}-01T00:00:00Z"
            t1 = f"{y}-{m + 1:02d}-01T00:00:00Z" if m < 12 else f"{y + 1}-01-01T00:00:00Z"
            sel = f"[({t0}):1:({t1})][({b['lat0'] - 2}):1:({b['lat1'] + 2})][({b['lon0'] - 2}):1:({b['lon1'] + 2})]"
            get(SLA + sel, f"{outdir}/sla_{y}_{m:02d}.nc", binary=True)


if __name__ == "__main__":
    main(sys.argv[1], [int(y) for y in sys.argv[2:]])
