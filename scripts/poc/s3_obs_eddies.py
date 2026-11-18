"""S3 (v3): observed eddies from DUACS ADT with the same detector as the forecasts (s6_forecast_eddies.detect),
then classify every QC'd Argo profile: inside an anticyclone, a cyclone, or outside (largest containing eddy wins).
Outputs:
  data/poc2/obs_eddies.csv       one row per observed eddy per day
  data/poc2/obs_eddy_class.csv   per profile: platform_number, cycle_number, kind_pet, radius_pet, amp_pet,
                                 lon_c_pet, lat_c_pet (column names kept for s7)

  python scripts/poc/s3_obs_eddies.py data/poc2 data/obs/duacs_my_2024q1.nc [more DUACS files]
"""
import os, sys
import numpy as np, pandas as pd, xarray as xr
from matplotlib.path import Path
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles
from s6_forecast_eddies import detect


def main(out, *duacs_files):
    meta = load_profiles(out)
    adt = xr.concat([xr.open_dataset(f).adt for f in duacs_files], dim="time")
    adt = adt.sel(time=~adt.indexes["time"].duplicated()).sortby("time")
    lat, lon = adt.latitude.values, adt.longitude.values
    rows, cls = [], []
    for day, prof in meta.groupby("day"):
        sel = adt.sel(time=adt.time.dt.floor("D") == np.datetime64(day))
        if sel.sizes["time"] == 0:
            continue
        ed = detect(sel.isel(time=0).values, lat, lon, day.to_pydatetime(), contours=True)
        rows += [dict(valid=day.date(), sign=e[0], lon=e[1], lat=e[2], amp_m=e[3], radius_km=e[4]) for e in ed]
        xy = prof[["longitude", "latitude"]].to_numpy()
        best = [None] * len(prof)
        for e in ed:
            inside = Path(np.column_stack([e[5], e[6]])).contains_points(xy)
            for j in np.flatnonzero(inside):
                if best[j] is None or e[4] > best[j][4]:
                    best[j] = e
        for j, (_, r) in enumerate(prof.iterrows()):
            e = best[j]
            cls.append(dict(platform_number=int(r.platform_number), cycle_number=int(r.cycle_number),
                            kind_pet="outside" if e is None else ("anticyclone" if e[0] > 0 else "cyclone"),
                            radius_pet=np.nan if e is None else e[4], amp_pet=np.nan if e is None else e[3],
                            lon_c_pet=np.nan if e is None else e[1], lat_c_pet=np.nan if e is None else e[2]))
    pd.DataFrame(rows).to_csv(f"{out}/obs_eddies.csv", index=False)
    c = pd.DataFrame(cls); c.to_csv(f"{out}/obs_eddy_class.csv", index=False)
    e = pd.DataFrame(rows)
    strong = c[(c.radius_pet >= 50) & (c.amp_pet >= 0.05)]
    print(f"eddies per map {e.groupby('valid').size().median():.0f} (strong {e[(e.radius_km >= 50) & (e.amp_m >= 0.05)].groupby('valid').size().median():.0f}), "
          f"median amp {100 * e.amp_m.median():.1f} cm, median radius {e.radius_km.median():.0f} km")
    print("profiles:", len(c), "| in strong eddies:", strong.kind_pet.value_counts().to_dict())


if __name__ == "__main__":
    main(*sys.argv[1:])
