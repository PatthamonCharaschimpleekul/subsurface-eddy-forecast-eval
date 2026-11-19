"""Shared settings and forecast-store openers for the POC."""
import numpy as np
import pandas as pd
import xarray as xr
import fsspec
import os

REGIONS = {"ke": dict(lat0=25.0, lat1=45.0, lon0=130.0, lon1=170.0),    # Kuroshio Extension (main study)
           "gs": dict(lat0=25.0, lat1=45.0, lon0=-80.0, lon1=-40.0)}   # Gulf Stream, same size; steric test only
REGION = os.environ.get("REGION", "ke")
BOX = REGIONS[REGION]
DEPTHS = np.arange(10.0, 501.0, 10.0)        # common analysis depths (m)
ZMAX_READ = 560.0                              # read forecast levels down to here
POC_STARTS = pd.date_range("2024-01-03", "2024-03-27", freq="7D")  # 13 weekly runs
LEADS = range(1, 10)                           # scored lead days; lead 0 = nowcast, never scored
SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya"]  # LangYa: 2024 only, 7 lead days
B = "https://s3.waw3-1.cloudferro.com/oceanbench-bucket"


def open_forecast(system, start, variables=("thetao", "zos")):
    """Return the run as a lazy Dataset cut to the box, time = lead day 0..9, depth <= ZMAX_READ."""
    d = start.strftime("%Y%m%d")
    if system == "glo12":  # GLO12 stores one zarr group per variable; file named by run date = start + 1 day
        url = f"{B}/dev/additionnal-data/GLO12/glo12_rg_1d-m_fcst_R{(start + pd.Timedelta(days=1)):%Y%m%d}.zarr"
        m = fsspec.get_mapper(url)
        ds = xr.merge([xr.open_zarr(m, group=v, consolidated=True)[[v]] for v in variables])
    else:
        path = {"wenhai": "wenhai/v2", "xihe": "xihe", "glonet": "glonet", "langya": "langya"}[system]
        ds = xr.open_zarr(fsspec.get_mapper(f"{B}/public/ml-forecast-outputs/{path}/{d}.zarr"), consolidated=True)[list(variables)]
    ds = ds.isel(time=slice(0, 10))
    t0 = pd.Timestamp(ds.time.values[0]).normalize()
    assert t0 == start, (system, start, t0)  # lead index k must mean day start + k
    ds = ds.sel(latitude=slice(BOX["lat0"] - 0.5, BOX["lat1"] + 0.5), longitude=slice(BOX["lon0"] - 0.5, BOX["lon1"] + 0.5))
    if "depth" in ds.dims:
        ds = ds.sel(depth=slice(0, ZMAX_READ))
    return ds


def to_depths(z, values, depths=DEPTHS):
    """Linear interpolation of one profile to `depths`; NaN outside the sampled range."""
    ok = np.isfinite(values) & np.isfinite(z)
    if ok.sum() < 2:
        return np.full(len(depths), np.nan)
    z, v = z[ok], values[ok]
    order = np.argsort(z)
    z, v = z[order], v[order]
    out = np.interp(depths, z, v)
    out[(depths < z[0]) | (depths > z[-1])] = np.nan
    return out


def load_profiles(out):
    """QC'd Argo profile table from S2, with the UTC calendar day of each profile."""
    z = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)
    meta = pd.DataFrame.from_records(z["meta"])
    meta["day"] = pd.to_datetime(meta.time).dt.tz_localize(None).dt.normalize()
    return meta
