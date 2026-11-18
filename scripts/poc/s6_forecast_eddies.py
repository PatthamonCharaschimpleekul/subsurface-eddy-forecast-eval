"""S6 (v3): one eddy detector for observations and forecasts, following Lombardi et al. (2026) and the AVISO
META 4.0 atlas: detect on absolute sea level (observed ADT, model zos) so no reference mean is needed, on a common
1/4 deg grid, with the same py-eddy-tracker settings (700 km high-pass, 2 mm contour step).
Output: data/poc2/s6_eddies.csv, one row per forecast eddy: system, start, valid, sign (+1 anticyclone), lon, lat,
radius_km, amp_m.

  python scripts/poc/s6_forecast_eddies.py data/poc2
"""
import glob, os, sys, logging
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from py_eddy_tracker.dataset.grid import RegularGridDataset
from s5_extract import unpack, Z_SCALE
from common import SYSTEMS

logging.getLogger("pet").setLevel(logging.ERROR)
HIGHPASS_KM = 700  # META 4.0 / Lombardi et al. (2026)


def to_quarter_degree(field, lat, lon):
    """Block-average to 1/4 deg (1/12 -> 3x3, 1/8 -> 2x2); 1/4 deg input is returned unchanged."""
    f = int(round(0.25 / float(abs(lat[1] - lat[0]))))
    if f <= 1:
        return field, lat, lon
    ny, nx = (field.shape[0] // f) * f, (field.shape[1] // f) * f
    with np.errstate(all="ignore"):
        field = np.nanmean(field[:ny, :nx].reshape(ny // f, f, nx // f, f), axis=(1, 3))
    return field, lat[:ny].reshape(-1, f).mean(1), lon[:nx].reshape(-1, f).mean(1)


def detect(ssh, lat, lon, date, contours=False):
    """Absolute sea level (lat, lon) in m -> list of (sign, lon_c, lat_c, amp_m, radius_km[, contour_lon, contour_lat])."""
    ssh, lat, lon = to_quarter_degree(ssh, lat, lon)
    g = RegularGridDataset.with_array(coordinates=("lon", "lat"),
                                      datas=dict(h=np.ma.masked_invalid(ssh.T), lon=lon, lat=lat), centered=True)
    g.add_uv("h")
    g.bessel_high_filter("h", HIGHPASS_KM)
    a, c = g.eddy_identification("h", "u", "v", date, 0.002, pixel_limit=(5, 2000), shape_error=55,
                                 force_height_unit="m", force_speed_unit="m/s")
    out = []
    for sign, obs in ((1, a), (-1, c)):
        for k in range(len(obs)):
            row = (sign, obs.lon[k], obs.lat[k], obs.amplitude[k], obs.radius_e[k] / 1e3)
            out.append(row + ((obs.contour_lon_e[k], obs.contour_lat_e[k]) if contours else ()))
    return out


def main(out):
    rows = []
    for system in SYSTEMS + ["nowcast"]:
        files = sorted(glob.glob(f"{out}/fc/{system}_*.npz"))
        for f in files:
            m = np.load(f)
            start = os.path.basename(f).split("_")[1][:8]
            Z = unpack(m["zos"], Z_SCALE)
            for k, valid in enumerate(pd.to_datetime(m["times"])):
                for sign, lo, la, amp, r in detect(Z[k], m["lat"], m["lon"], valid.to_pydatetime()):
                    rows.append(dict(system=system, start=start, valid=valid.date(), sign=sign, lon=lo, lat=la,
                                     radius_km=r, amp_m=amp))
        if files:
            print(system, "done", len(files), "runs", flush=True)
    pd.DataFrame(rows).to_csv(f"{out}/s6_eddies.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
