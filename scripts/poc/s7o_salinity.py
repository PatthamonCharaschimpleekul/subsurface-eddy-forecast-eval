"""S7o: salinity pilot against Argo, using the fields already stored for the steric test (s5b: 13 runs x 2 valid
days, T and S 0-541 m), so no extra download. Same valid date for every system (start+1 and start+7; LangYa
start+1 and start+6); AI leads are therefore one day longer than GLO12's. Point sampling, 100-400 m band.
Reference (applied identically to Argo and forecasts):
  salinity: local background only = median of outside-eddy Argo S within 5 deg and +-15 days (no WOA salinity here)
  temperature: WOA23 + local background as in s7 (main reference), plus background-only as a reference check
Strength = regression through the origin of forecast band anomaly on observed band anomaly; 95% CI by float bootstrap;
differences from GLO12 on the same profiles.
  python scripts/poc/s7o_salinity.py data/poc2 data/poc2/obs_eddy_class.csv
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles, DEPTHS
from s5_extract import unpack, T_SCALE
from s5b_steric_extract import S_SCALE, S_OFFSET
from s7_eval import sample
from s7_metrics import climatology_at, background

SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya"]
BAND = (DEPTHS >= 100) & (DEPTHS <= 400)
rng = np.random.default_rng(0)


def main(out, obs_class):
    meta = load_profiles(out).reset_index(drop=True)
    z = np.load(f"{out}/argo_profiles.npz", allow_pickle=True); Tobs, Sobs = z["T"], z["S"]
    cls = pd.read_csv(obs_class)
    strong = (cls.radius_pet >= 50) & (cls.amp_pet >= 0.05) & cls.kind_pet.isin(["anticyclone", "cyclone"])
    kind = {(int(r.platform_number), int(r.cycle_number)): (r.kind_pet if s else "outside") for (_, r), s in zip(cls.iterrows(), strong)}
    kinds = np.array([kind.get((int(p), int(c)), "outside") for p, c in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc"))
    ref = {"S": background(meta, Sobs, kinds), "T": clim + background(meta, Tobs - clim, kinds), "T_bg": background(meta, Tobs, kinds)}
    obs = {"S": Sobs, "T": Tobs, "T_bg": Tobs}

    day_rows = {d: g.index.values for d, g in meta.groupby("day")}
    rows, F = [], {"S": [], "T": []}
    for s in SYSTEMS:
        for f in sorted(glob.glob(f"{out}/steric/{s}_*.npz")):
            m = np.load(f); T, S = unpack(m["T"], T_SCALE), unpack(m["S"], S_SCALE) + S_OFFSET
            for k, t in enumerate(pd.to_datetime(m["times"])):
                idx = day_rows.get(t.normalize())
                if idx is None:
                    continue
                pts = np.column_stack([meta.latitude.values[idx], meta.longitude.values[idx]])
                F["T"].append(sample(T[k], m["depth"], m["lat"], m["lon"], pts))
                F["S"].append(sample(S[k], m["depth"], m["lat"], m["lon"], pts))
                rows += [dict(system=s, start=os.path.basename(f).split("_")[1][:8], k=k, row=i) for i in idx]
    P = pd.DataFrame(rows); F = {v: np.concatenate(a) for v, a in F.items()}; F["T_bg"] = F["T"]
    P["kind"], P["float"] = kinds[P.row], meta.platform_number.values[P.row]
    for v in ["S", "T", "T_bg"]:
        ao = obs[v][P.row] - ref[v][P.row]; af = F[v] - ref[v][P.row]
        P[f"o_{v}"] = np.nanmean(np.where(BAND, ao, np.nan)[:, BAND], 1)
        P[f"f_{v}"] = np.nanmean(np.where(BAND, af, np.nan)[:, BAND], 1)
        P[f"e_{v}"] = np.sqrt(np.nanmean((af - ao)[:, BAND] ** 2, 1))
    P.to_csv(f"{out}/s7o_salinity_pairs.csv", index=False)

    lines = []; say = lambda x="": (print(x), lines.append(x))
    say("Salinity pilot vs Argo (13 runs x 2 valid days, point sampling, 100-400 m band). Strength = through-origin slope")
    say("of forecast on observed band anomaly [95% float bootstrap]; diff = system minus GLO12 on the same profiles.")
    thr = lambda o, f: (f * o).sum() / (o * o).sum()
    for v, unit in [("S", "psu"), ("T", "C"), ("T_bg", "C (background-only reference)")]:
        say(f"\n== {v}  ({unit})")
        for kd in ["anticyclone", "cyclone", "outside"]:
            g0 = P[(P.system == "glo12") & (P.kind == kd)].dropna(subset=[f"o_{v}", f"f_{v}"])
            say(f"-- {kd}: n_profiles={len(g0)}, floats={g0.float.nunique()}, Argo mean {g0[f'o_{v}'].mean():+.3f} "
                f"(SD {g0[f'o_{v}'].std():.3f})")
            for s in SYSTEMS:
                g = P[(P.system == s) & (P.kind == kd)].dropna(subset=[f"o_{v}", f"f_{v}"])
                m = g.merge(g0[["row", "k", "start", f"f_{v}", f"e_{v}"]], on=["row", "k", "start"], suffixes=("", "_g"))
                fl = m.float.values; ids = np.unique(fl); ix = {q: np.flatnonzero(fl == q) for q in ids}
                def fn(j):
                    a = m.iloc[j]
                    return np.r_[thr(a[f"o_{v}"].values, a[f"f_{v}"].values), thr(a[f"o_{v}"].values, a[f"f_{v}_g"].values),
                                 a[f"e_{v}"].mean(), a[f"e_{v}_g"].mean()]
                v0 = fn(np.arange(len(m)))
                bs = np.array([fn(np.concatenate([ix[q] for q in rng.choice(ids, len(ids))])) for _ in range(1000)])
                ci = lambda a: np.percentile(a, [2.5, 97.5])
                c1, cd, ce = ci(bs[:, 0]), ci(bs[:, 0] - bs[:, 1]), ci(bs[:, 2] - bs[:, 3])
                txt = f"   {s:7s} n={len(m):4d} mean fc {m[f'f_{v}'].mean():+.3f}  strength {v0[0]:.2f} [{c1[0]:.2f},{c1[1]:.2f}]  RMSE {v0[2]:.3f}"
                if s != "glo12":
                    txt += f"  (diff strength {v0[0] - v0[1]:+.2f} [{cd[0]:+.2f},{cd[1]:+.2f}], RMSE {v0[2] - v0[3]:+.3f} [{ce[0]:+.3f},{ce[1]:+.3f}])"
                say(txt)
    open(f"{out}/s7o_salinity.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
