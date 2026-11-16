"""S4: WOA23 monthly 0.25 deg climatology (1991-2020 decadal average "decav"), cut to the box, converted to
potential temperature.  Output: data/poc/woa23_theta.nc (month, depth, lat, lon)

  python scripts/poc/s4_woa.py data/poc 1 2 3 4
"""
import os, sys
import numpy as np, xarray as xr, gsw
sys.path.insert(0, os.path.dirname(__file__))
from common import BOX

URL = "https://www.ncei.noaa.gov/thredds-ocean/dodsC/woa23/DATA/{v}/netcdf/decav/0.25/woa23_decav_{c}{m:02d}_04.nc"


def month(m):
    b = BOX
    sel = dict(lat=slice(b["lat0"] - 1, b["lat1"] + 1), lon=slice(b["lon0"] - 1, b["lon1"] + 1), depth=slice(0, 600))
    t = xr.open_dataset(URL.format(v="temperature", c="t", m=m), decode_times=False).t_an.isel(time=0).sel(**sel).load()
    s = xr.open_dataset(URL.format(v="salinity", c="s", m=m), decode_times=False).s_an.isel(time=0).sel(**sel).load()
    lat, lon, z = np.meshgrid(t.lat, t.lon, t.depth, indexing="ij")
    p = gsw.p_from_z(-z.transpose(2, 0, 1), lat.transpose(2, 0, 1))
    sa = gsw.SA_from_SP(s.values, p, lon.transpose(2, 0, 1), lat.transpose(2, 0, 1))
    th = gsw.pt0_from_t(sa, t.values, p)
    return xr.DataArray(th, coords=t.coords, dims=t.dims, name="theta").drop_vars("time", errors="ignore")


def main(out, months):
    da = xr.concat([month(m) for m in months], dim=xr.DataArray(months, dims="month", name="month"))
    da.to_dataset().to_netcdf(f"{out}/woa23_theta.nc")
    print(da.sizes, "range", float(da.min()), float(da.max()))


if __name__ == "__main__":
    main(sys.argv[1], [int(m) for m in sys.argv[2:]])
