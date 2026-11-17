"""S6 (v2): detect eddies in every saved forecast sea-level map (and in the GLO12 nowcast used for persistence).
Sea level anomaly = zos minus that system's mean zos over all its maps in the period, block-averaged to 1/4 deg
(the observed grid) before py-eddy-tracker. Output: data/poc2/s6_eddies.csv with one row per detected eddy:
system, start, valid, sign (+1 anticyclone), lon, lat, radius_km, amp_m.

  python scripts/poc/s6_forecast_eddies.py data/poc2
"""
import glob, os, sys, logging
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from py_eddy_tracker.dataset.grid import RegularGridDataset
from s5_extract import unpack, Z_SCALE

logging.getLogger("pet").setLevel(logging.ERROR)


def detect(sla, lat, lon, date):
    """sla (lat, lon) in m -> list of (sign, lon_c, lat_c, amp_m, radius_km)."""
    # Block-average 1/12 deg fields to 1/4 deg, the grid of the observed sea level, so that every system is
    # detected at the same resolution as the truth (at 1/12 deg small-scale extrema split large eddies).
    f = int(round(0.25 / float(abs(lat[1] - lat[0]))))
    if f > 1:
        ny, nx = (sla.shape[0] // f) * f, (sla.shape[1] // f) * f
        with np.errstate(all="ignore"):
            sla = np.nanmean(sla[:ny, :nx].reshape(ny // f, f, nx // f, f), axis=(1, 3))
        lat = lat[:ny].reshape(-1, f).mean(1); lon = lon[:nx].reshape(-1, f).mean(1)
    g = RegularGridDataset.with_array(coordinates=("lon", "lat"),
                                      datas=dict(sla=np.ma.masked_invalid(sla.T), lon=lon, lat=lat), centered=True)
    g.add_uv("sla")
    g.bessel_high_filter("sla", 500)
    a, c = g.eddy_identification("sla", "u", "v", date, 0.002, pixel_limit=(5, 2000), shape_error=55,
                                 force_height_unit="m", force_speed_unit="m/s")
    out = []
    for sign, obs in ((1, a), (-1, c)):
        out += [(sign, obs.lon[k], obs.lat[k], obs.amplitude[k], obs.radius_e[k] / 1e3) for k in range(len(obs))]
    return out


def obs_mean_sla(obs_dir, days):
    """Mean observed SLA (NOAA blended, 1993-2012 reference) over the given days."""
    import xarray as xr
    files = sorted({f"{obs_dir}/sla_{d.year}_{d.month:02d}.nc" for d in days})
    sla = xr.concat([xr.open_dataset(f).sla for f in files], dim="time")
    sla = sla.sel(time=~sla.indexes["time"].duplicated())
    return sla.sel(time=sla.time.dt.floor("D").isin(np.array(days, dtype="datetime64[ns]"))).mean("time")


def main(out, obs_dir="data/pilot"):
    import xarray as xr
    rows = []
    for system in ["glo12", "wenhai", "xihe", "glonet", "nowcast"]:
        files = sorted(glob.glob(f"{out}/fc/{system}_*.npz"))
        if not files:
            continue
        maps = [np.load(f) for f in files]
        days = sorted({pd.Timestamp(t) for m in maps for t in m["times"]})
        # Give the model sea level the observed reference: zos - model period mean + observed period-mean SLA.
        # Otherwise eddies that persist through the period vanish from the model SLA but not from the observed SLA.
        mean_model = np.nanmean(np.concatenate([unpack(m["zos"], Z_SCALE) for m in maps]), axis=0)
        om = obs_mean_sla(obs_dir, days).interp(latitude=xr.DataArray(maps[0]["lat"], dims="latitude"),
                                                longitude=xr.DataArray(maps[0]["lon"], dims="longitude")).values
        mean = mean_model - np.where(np.isfinite(om), om, 0.0)
        for f, m in zip(files, maps):
            start = os.path.basename(f).split("_")[1][:8]
            Z = unpack(m["zos"], Z_SCALE)
            for k, valid in enumerate(pd.to_datetime(m["times"])):
                for sign, lo, la, amp, r in detect(Z[k] - mean, m["lat"], m["lon"], valid.to_pydatetime()):
                    rows.append(dict(system=system, start=start, valid=valid.date(), sign=sign, lon=lo, lat=la,
                                     radius_km=r, amp_m=amp))
        print(system, "done", len(files), "runs", flush=True)
    pd.DataFrame(rows).to_csv(f"{out}/s6_eddies.csv", index=False)


if __name__ == "__main__":
    main(*sys.argv[1:3])
