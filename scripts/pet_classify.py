"""Classify Argo profiles as inside/outside eddies detected by py-eddy-tracker on NOAA daily SLA.
Usage: python pet_classify.py DATADIR YEAR [MAXDAYS]
Writes DATADIR/argo_YEAR_eddy_class_pet.csv with kind, radius (km), amp (m) of the effective contour.
"""
import glob, sys, time
import numpy as np, pandas as pd
from netCDF4 import Dataset, num2date
from matplotlib.path import Path
from py_eddy_tracker.dataset.grid import RegularGridDataset


def day_files(datadir, year):
    out = []
    for f in sorted(glob.glob(f"{datadir}/sla_{year}_*.nc")):
        with Dataset(f) as nc:
            t = nc.variables["time"]
            for i, d in enumerate(num2date(t[:], t.units, only_use_cftime_datetimes=False)):
                out.append((pd.Timestamp(d.year, d.month, d.day), f, i))
    seen, uniq = set(), []
    for d, f, i in out:
        if d not in seen:
            seen.add(d); uniq.append((d, f, i))
    return uniq


def detect(f, i, date):
    g = RegularGridDataset(f, "longitude", "latitude", indexs=dict(time=i), centered=True)
    g.add_uv("sla")
    g.bessel_high_filter("sla", 500)  # 500 km high-pass, as in py-eddy-tracker examples
    a, c = g.eddy_identification("sla", "u", "v", date.to_pydatetime(), 0.002, pixel_limit=(5, 2000), shape_error=55)
    eddies = []
    for sign, obs in ((1, a), (-1, c)):
        for k in range(len(obs)):
            lon, lat = obs.contour_lon_e[k], obs.contour_lat_e[k]
            eddies.append((sign, Path(np.column_stack([lon, lat])), obs.radius_e[k] / 1e3, obs.amplitude[k],
                           obs.lon[k], obs.lat[k]))
    return eddies


def main(datadir, year, maxdays=None):
    a = pd.read_csv(f"{datadir}/argo_{year}_eddy_class.csv")
    a["day"] = pd.to_datetime(a.time).dt.normalize()
    a["kind_pet"] = "outside"; a["radius_pet"] = np.nan; a["amp_pet"] = np.nan
    a["lon_c_pet"] = np.nan; a["lat_c_pet"] = np.nan
    days = {d: (f, i) for d, f, i in day_files(datadir, year)}
    n_eddy, t0 = [], time.time()
    groups = list(a.groupby("day"))[: maxdays or None]
    for day, grp in groups:
        if day not in days:
            a.loc[grp.index, "kind_pet"] = "no_sla"; continue
        ed = detect(*days[day], day); n_eddy.append(len(ed))
        xy = grp[["longitude", "latitude"]].to_numpy()
        for sign, p, r, amp, clon, clat in ed:
            for j in np.flatnonzero(p.contains_points(xy)):
                idx = grp.index[j]
                if a.at[idx, "kind_pet"] == "outside" or r > a.at[idx, "radius_pet"]:
                    a.at[idx, "kind_pet"] = "anticyclone" if sign > 0 else "cyclone"
                    a.at[idx, "radius_pet"] = r; a.at[idx, "amp_pet"] = amp
                    a.at[idx, "lon_c_pet"] = clon; a.at[idx, "lat_c_pet"] = clat
    done = a[a.day.isin([d for d, _ in groups])]
    done.to_csv(f"{datadir}/argo_{year}_eddy_class_pet.csv", index=False)
    print(f"{year}: {len(groups)} days in {time.time()-t0:.0f}s, eddies/map {np.mean(n_eddy):.0f}")
    strong = (done.radius_pet >= 50) & (done.amp_pet >= 0.05)
    print("PET strong:", done[strong].kind_pet.value_counts().to_dict(),
          "| simplified strong:", done[(done.radius >= 50) & (done.amp >= 0.05)].kind.value_counts().to_dict())
    same = (done.kind_pet == done.kind).mean()
    print(f"agreement inside/outside/type (all thresholds): {100*same:.0f}%")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else None)
