"""S6: detect eddies in each forecast's sea level (zos minus that system's mean zos over the POC maps), then
match every in-eddy Argo pair to the nearest forecast eddy of the same polarity.
Output: data/poc/s6_matches.csv  (system, start, lead, platform_number, cycle_number, matched, pos_err_km,
amp_f, radius_f, n_eddies)

  python scripts/poc/s6_forecast_eddies.py data/poc data/pilot/argo_2024_eddy_class_pet.csv
"""
import glob, os, sys, datetime, logging
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from py_eddy_tracker.dataset.grid import RegularGridDataset

logging.getLogger("pet").setLevel(logging.ERROR)
R_EARTH = 6371.0


def km(lon1, lat1, lon2, lat2):
    p1, p2 = np.deg2rad(lat1), np.deg2rad(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.deg2rad(lon2 - lon1) / 2) ** 2
    return 2 * R_EARTH * np.arcsin(np.sqrt(a))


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


def main(out, obs_class):
    obs = pd.read_csv(obs_class)
    obs = obs[obs.kind_pet.isin(["anticyclone", "cyclone"])].set_index(["platform_number", "cycle_number"])
    rows = []
    for system in ["glo12", "wenhai", "xihe", "glonet"]:
        files = sorted(glob.glob(f"{out}/fc/{system}_*.npz"))
        maps = [np.load(f) for f in files]
        stack = np.concatenate([m["zos"][np.isin(m["zos_leads"], range(1, 10))] for m in maps])
        mean = np.nanmean(stack, axis=0)  # shortcut: POC-period mean as reference; full run uses the 3-year mean
        for f, m in zip(files, maps):
            start = pd.Timestamp(os.path.basename(f).split("_")[1][:8])
            keys, leads = m["keys"], m["lead"]
            for k in range(1, 10):
                sel = [i for i in np.flatnonzero(leads == k) if tuple(keys[i]) in obs.index]
                if not sel:
                    continue
                zi = int(np.flatnonzero(m["zos_leads"] == k)[0])
                day = (start + pd.Timedelta(days=k)).to_pydatetime()
                ed = detect(m["zos"][zi] - mean, m["lat"], m["lon"], day)
                for i in sel:
                    o = obs.loc[tuple(keys[i])]
                    o = o.iloc[0] if isinstance(o, pd.DataFrame) else o
                    sign = 1 if o.kind_pet == "anticyclone" else -1
                    cand = [e for e in ed if e[0] == sign]
                    d = np.array([km(o.lon_c_pet, o.lat_c_pet, e[1], e[2]) for e in cand]) if cand else np.array([])
                    j = int(np.argmin(d)) if len(d) else None
                    ok = j is not None and d[j] <= max(o.radius_pet, 50.0)
                    rows.append(dict(system=system, start=start.date(), lead=k, platform_number=keys[i][0],
                                     cycle_number=keys[i][1], matched=ok, pos_err_km=d[j] if ok else np.nan,
                                     amp_f=cand[j][3] if ok else np.nan, radius_f=cand[j][4] if ok else np.nan,
                                     n_eddies=len(ed)))
        print(system, "done", flush=True)
    pd.DataFrame(rows).to_csv(f"{out}/s6_matches.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
