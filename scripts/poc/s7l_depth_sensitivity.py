"""S7l: does cutting the analysis to 100-450 m change the conclusions? Uses the 13 Jan-Mar 2024 runs, which were
stored full depth (LangYa excluded: stored 90-460 m only). Same pairs, references and point sampling as s7_eval;
strength (regression slope) and heat content bias for several layers, 95% float bootstrap.
  python scripts/poc/s7l_depth_sensitivity.py data/poc2 data/poc2/obs_eddy_class.csv"""
import os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS, POC_STARTS, load_profiles
from s7_metrics import climatology_at, background
from s7_eval import build_pairs

SYS = ["glo12", "wenhai", "xihe", "glonet", "persistence"]
LAYERS = {"10-100": (10, 100), "100-400 (primary)": (100, 400), "100-450": (100, 450), "400-500": (400, 500), "10-500": (10, 500)}
rng = np.random.default_rng(0)
RHO_CP = 1025 * 3990.0


def main(out, obs_class):
    meta = load_profiles(out).reset_index(drop=True)
    Tobs = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)["T"]
    cls = pd.read_csv(obs_class)
    strong = (cls.radius_pet >= 50) & (cls.amp_pet >= 0.05) & cls.kind_pet.isin(["anticyclone", "cyclone"])
    obs = {(int(r.platform_number), int(r.cycle_number)):
           dict(kind=r.kind_pet if s else "outside", lon_c=r.lon_c_pet, lat_c=r.lat_c_pet, radius=r.radius_pet, amp=r.amp_pet)
           for (_, r), s in zip(cls.iterrows(), strong)}
    kinds = np.array([obs.get((int(p), int(c)), {"kind": "outside"})["kind"] for p, c in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc"))
    C = clim + background(meta, Tobs - clim, kinds)
    eddies = pd.read_csv(f"{out}/s6_eddies.csv"); eddies["valid"] = pd.to_datetime(eddies.valid).dt.date
    pairs, Tp, _, _ = build_pairs(out, meta, obs, eddies, starts=set(POC_STARTS), systems=SYS)
    keep = (pairs.lead >= 1).values & (pairs.kind != "outside").values
    pairs, Tp = pairs[keep].reset_index(drop=True), Tp[keep]
    Ao, Af = (Tobs - C)[pairs.row.values], Tp - C[pairs.row.values]
    lines = [f"Jan-Mar 2024, 13 runs, in-eddy pairs {len(pairs)}, lead 1-9, point sampling. Slope [95% CI by float]; "
             "heat content bias in % of the Argo layer heat content. Only profiles with data over the whole layer."]
    for kd in ["anticyclone", "cyclone"]:
        lines.append(f"-- {kd}")
        a = np.nanmean(Ao[(pairs.kind == kd).values], 0)
        lines.append("   Argo composite: " + ", ".join(f"{int(z)} m {a[i]:+.2f}" for i, z in enumerate(DEPTHS) if z in (10, 50, 100, 200, 300, 400, 450, 500)))
        for name, (z0, z1) in LAYERS.items():
            Z = (DEPTHS >= z0) & (DEPTHS <= z1)
            txt = []
            for s in SYS:
                sel = ((pairs.system == s) & (pairs.kind == kd)).values
                sel &= np.isfinite(Ao[:, Z]).all(1) & np.isfinite(Af[:, Z]).all(1)
                bo, bf = Ao[sel][:, Z].mean(1), Af[sel][:, Z].mean(1); fl = pairs.platform_number.values[sel]
                if sel.sum() < 20:
                    txt.append(f"{s} n<20"); continue
                sl = lambda k: (bo[k] * bf[k]).sum() / (bo[k] ** 2).sum()
                ids = np.unique(fl); idx = {q: np.flatnonzero(fl == q) for q in ids}
                bs = [sl(np.concatenate([idx[q] for q in rng.choice(ids, len(ids))])) for _ in range(500)]
                hc = 100 * (bf.mean() - bo.mean()) / bo.mean()
                txt.append(f"{s} {sl(np.arange(len(bo))):.2f} [{np.percentile(bs, 2.5):.2f},{np.percentile(bs, 97.5):.2f}] HC {hc:+.0f}% (n={sel.sum()})")
            lines.append(f"   {name:18s} " + " | ".join(txt))
    open(f"{out}/s7l_depth_sensitivity.txt", "w").write("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
