"""S7r: full-column composites (10-500 m) from the 13 January-March 2024 runs, the only runs stored at full depth
(April-December were extracted at 90-460 m; LangYa only at 90-460 m throughout). Same reference, pairing and
displacement correction as s7_eval, no depth mask, so surface and subsurface layers can be compared on one profile.
  data/poc2/s7r_full_column.npz   Ao, Ap, As (anomaly profiles on DEPTHS), depths; rows match s7r_full_column.csv
  python scripts/poc/s7r_full_column.py data/poc2 data/poc2/obs_eddy_class.csv
"""
import os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles, DEPTHS, POC_STARTS, SYSTEMS
from s7_eval import build_pairs
from s7_metrics import climatology_at, background


def main(out, obs_class):
    meta = load_profiles(out).reset_index(drop=True)
    Tobs = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)["T"]
    cls = pd.read_csv(obs_class)
    strong = (cls.radius_pet >= 50) & (cls.amp_pet >= 0.05) & cls.kind_pet.isin(["anticyclone", "cyclone"])
    obs = {(int(r.platform_number), int(r.cycle_number)):
           dict(kind=r.kind_pet if s else "outside", lon_c=r.lon_c_pet, lat_c=r.lat_c_pet, radius=r.radius_pet, amp=r.amp_pet)
           for (_, r), s in zip(cls.iterrows(), strong)}
    kinds = np.array([obs.get((int(p), int(c)), {"kind": "outside"})["kind"] for p, c in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc")); C = clim + background(meta, Tobs - clim, kinds)
    eddies = pd.read_csv(f"{out}/s6_eddies.csv"); eddies["valid"] = pd.to_datetime(eddies.valid).dt.date
    pairs, Tp, Ts, _ = build_pairs(out, meta, obs, eddies, starts=list(POC_STARTS), systems=SYSTEMS + ["persistence"])
    keep = (pairs.lead >= 1).values
    pairs, Tp, Ts = pairs[keep].reset_index(drop=True), Tp[keep], Ts[keep]
    rows = pairs.row.values
    Ao, Ap, As = Tobs[rows] - C[rows], Tp - C[rows], Ts - C[rows]
    pairs.to_csv(f"{out}/s7r_full_column.csv", index=False)
    np.savez_compressed(f"{out}/s7r_full_column.npz", Ao=Ao.astype("float32"), Ap=Ap.astype("float32"),
                        As=As.astype("float32"), depths=DEPTHS)
    ins = pairs.kind != "outside"
    print(pairs[ins].groupby(["kind", "system"]).size().unstack())
    for kd in ["anticyclone", "cyclone"]:   # shallowest level each forecast reaches in the composite
        for s in SYSTEMS:
            sel = ((pairs.kind == kd) & (pairs.system == s)).values
            prof = np.nanmean(Ap[sel], 0); ok = np.isfinite(prof)
            print(kd, s, "levels", DEPTHS[ok].min() if ok.any() else None, "-", DEPTHS[ok].max() if ok.any() else None)


if __name__ == "__main__":
    main(*sys.argv[1:3])
