"""S7s: full-year, full-column composites of temperature, salinity and potential density (10-500 m, the depth range
of the stored Argo profiles) for all 52 runs of 2024, after the full-column download (s5c).
Sources: temperature from data/poc2/fc for the January-March runs stored at full depth, otherwise fc_full/*_T;
salinity from fc_full/*_S. Pairing, leads and displacement correction as s7_eval (build_pairs).
References (applied identically to Argo and forecasts):
  T      WOA23 + local outside-eddy Argo background (as s7_eval)
  S      local outside-eddy Argo background only (no salinity climatology stored)
  sigma0 potential density anomaly (TEOS-10, sigma-0 from SA and CT) minus its local outside-eddy Argo background
Outputs: s7s_pairs.csv, s7s_profiles.npz (Ao/Ap/As for T, S, D on DEPTHS; rows match the csv), s7s_full_year.txt
(layer strengths 10-100 / 100-400 / 400-500 m for T, S, sigma0, and the full-year salinity verification).
  python scripts/poc/s7s_full_year.py data/poc2 data/poc2/obs_eddy_class.csv
"""
import os, sys
import numpy as np, pandas as pd, xarray as xr, gsw
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles, DEPTHS, POC_STARTS, SYSTEMS
from s7_eval import build_pairs
from s7_metrics import climatology_at, background

SYS = SYSTEMS + ["persistence"]
LAYERS = {"10-100 m": (10, 100), "100-400 m": (100, 400), "400-500 m": (400, 500)}
rng = np.random.default_rng(0)
KEY = ["system", "start", "lead", "row"]


def sigma0(theta, sp, lat, lon):
    """potential density anomaly sigma-0 (kg/m3) on DEPTHS from potential temperature and practical salinity"""
    p = gsw.p_from_z(-DEPTHS[None, :], lat[:, None])
    sa = gsw.SA_from_SP(sp, p, lon[:, None], lat[:, None])
    return gsw.sigma0(sa, gsw.CT_from_pt(sa, theta))


def pairs_for(out, meta, obs, eddies, var):
    parts = []
    if var == "T":   # January-March temperature at full depth already in fc/ (LangYa only in fc_full)
        parts.append(build_pairs(out, meta, obs, eddies, starts=set(POC_STARTS), systems=[s for s in SYS if s != "langya"]))
        q1 = set(POC_STARTS)
        pr, Tp, Ts, H = build_pairs(out, meta, obs, eddies, systems=SYS, fc_dir="fc_full", var="T")
        dup = (pd.to_datetime(pr.start).isin(q1) & (pr.system != "langya")).values   # guard against double counting
        parts.append((pr[~dup].reset_index(drop=True), Tp[~dup], Ts[~dup], H[~dup]))
    else:
        parts.append(build_pairs(out, meta, obs, eddies, systems=SYS, fc_dir="fc_full", var="S"))
    pr = pd.concat([p[0] for p in parts], ignore_index=True)
    Tp, Ts = np.concatenate([p[1] for p in parts]), np.concatenate([p[2] for p in parts])
    keep = (pr.lead >= 1).values
    return pr[keep].reset_index(drop=True), Tp[keep], Ts[keep]


def slope_ci(o, f, fl):
    """through-origin slope sum(o f)/sum(o^2) with a 95% float-bootstrap interval (per-float sums)"""
    ok = np.isfinite(o) & np.isfinite(f); o, f, fl = o[ok], f[ok], fl[ok]
    ids, inv = np.unique(fl, return_inverse=True)
    a, b = np.bincount(inv, o * f, len(ids)), np.bincount(inv, o * o, len(ids))
    w = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=1000)
    bs = (w @ a) / (w @ b)
    return a.sum() / b.sum(), np.percentile(bs, 2.5), np.percentile(bs, 97.5), ok.sum()


def main(out, obs_class):
    meta = load_profiles(out).reset_index(drop=True)
    z = np.load(f"{out}/argo_profiles.npz", allow_pickle=True); Tobs, Sobs = z["T"], z["S"]
    cls = pd.read_csv(obs_class)
    strong = (cls.radius_pet >= 50) & (cls.amp_pet >= 0.05) & cls.kind_pet.isin(["anticyclone", "cyclone"])
    obs = {(int(r.platform_number), int(r.cycle_number)):
           dict(kind=r.kind_pet if s else "outside", lon_c=r.lon_c_pet, lat_c=r.lat_c_pet, radius=r.radius_pet, amp=r.amp_pet)
           for (_, r), s in zip(cls.iterrows(), strong)}
    kinds = np.array([obs.get((int(p), int(c)), {"kind": "outside"})["kind"] for p, c in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc"))
    Dobs = sigma0(Tobs, Sobs, meta.latitude.values, meta.longitude.values)
    ref = {"T": clim + background(meta, Tobs - clim, kinds), "S": background(meta, Sobs, kinds), "D": background(meta, Dobs, kinds)}
    eddies = pd.read_csv(f"{out}/s6_eddies.csv"); eddies["valid"] = pd.to_datetime(eddies.valid).dt.date

    pT, Tp, Ts = pairs_for(out, meta, obs, eddies, "T"); print("T pairs", len(pT), flush=True)
    pS, Sp, Ss = pairs_for(out, meta, obs, eddies, "S"); print("S pairs", len(pS), flush=True)
    pT["iT"], pS["iS"] = np.arange(len(pT)), np.arange(len(pS))
    for d in (pT, pS):
        d["start"] = pd.to_datetime(d.start).dt.date
    P = pT.merge(pS[KEY + ["iS"]], on=KEY, how="inner")
    iT, iS, rows = P.iT.values, P.iS.values, P.row.values
    lat, lon = meta.latitude.values[rows], meta.longitude.values[rows]
    A = {}
    for samp, TT, SS in (("p", Tp[iT], Sp[iS]), ("s", Ts[iT], Ss[iS])):
        A[f"T{samp}"] = TT - ref["T"][rows]
        A[f"S{samp}"] = SS - ref["S"][rows]
        A[f"D{samp}"] = sigma0(TT, SS, lat, lon) - ref["D"][rows]
    A["To"], A["So"], A["Do"] = Tobs[rows] - ref["T"][rows], Sobs[rows] - ref["S"][rows], Dobs[rows] - ref["D"][rows]
    P.drop(columns=["iT", "iS"]).to_csv(f"{out}/s7s_pairs.csv", index=False)
    np.savez_compressed(f"{out}/s7s_profiles.npz", depths=DEPTHS, **{k: v.astype("float32") for k, v in A.items()})

    lines = []; say = lambda x="": (print(x), lines.append(x))
    ins = (P.kind != "outside").values
    say(f"Full-year full-column composites: {ins.sum() // len(SYS)} in-eddy pairs per system (approx.), leads >= 1, point sampling.")
    say("Strength by layer = through-origin slope of forecast on observed layer-mean anomaly [95% float bootstrap].")
    for var, unit in (("T", "C"), ("S", "psu"), ("D", "kg/m3")):
        say(f"\n== {var} ({unit})")
        for kd in ["anticyclone", "cyclone"]:
            base = (P.kind == kd).values
            for lname, (a, b) in LAYERS.items():
                Z = (DEPTHS >= a) & (DEPTHS <= b)
                o_all = np.nanmean(A[f"{var}o"][:, Z], 1)
                txt = []
                for s in SYS:
                    sel = base & (P.system == s).values
                    f = np.nanmean(A[f"{var}p"][sel][:, Z], 1)
                    v, lo, hi, n = slope_ci(o_all[sel], f, P.platform_number.values[sel])
                    txt.append(f"{s} {v:.2f} [{lo:.2f},{hi:.2f}]")
                obsm = np.nanmean(o_all[base & (P.system == "glo12").values])
                say(f"   {kd:11s} {lname:9s} Argo mean {obsm:+.3f}: " + "  ".join(txt))
    # full-year salinity verification, 100-400 m: strength and RMSE, each AI system minus GLO12 (floats resampled jointly)
    say("\n== Salinity 100-400 m, full year: strength and RMSE; difference from GLO12 [95% float bootstrap, unpaired]")
    Z = (DEPTHS >= 100) & (DEPTHS <= 400)
    for kd in ["anticyclone", "cyclone"]:
        base = (P.kind == kd).values
        o_all, f_all = np.nanmean(A["So"][:, Z], 1), np.nanmean(A["Sp"][:, Z], 1)
        e2 = np.nanmean((A["Sp"][:, Z] - A["So"][:, Z]) ** 2, 1)
        ids = np.unique(P.platform_number.values[base]); W = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=1000)
        stats = {}
        for s in SYS:
            sel = base & (P.system == s).values & np.isfinite(o_all) & np.isfinite(f_all) & np.isfinite(e2)
            fl = P.platform_number.values[sel]; idx = np.searchsorted(ids, fl)
            S_ = {k: np.bincount(idx, w, len(ids)) for k, w in (("of", o_all[sel] * f_all[sel]), ("oo", o_all[sel] ** 2),
                                                                ("e2", e2[sel]), ("n", np.ones(sel.sum())))}
            stats[s] = (S_["of"].sum() / S_["oo"].sum(), np.sqrt(S_["e2"].sum() / S_["n"].sum()),
                        (W @ S_["of"]) / (W @ S_["oo"]), np.sqrt((W @ S_["e2"]) / (W @ S_["n"])), sel.sum())
        say(f"-- {kd}: Argo mean {np.nanmean(o_all[base & (P.system == 'glo12').values]):+.3f} psu")
        g = stats["glo12"]
        for s in SYS:
            v, r, bv, br, n = stats[s]
            t = f"   {s:11s} n={n:5d} strength {v:.2f} [{np.percentile(bv, 2.5):.2f},{np.percentile(bv, 97.5):.2f}]  RMSE {r:.3f}"
            if s != "glo12":
                dv, dr = bv - g[2], br - g[3]
                t += (f"  (vs GLO12: strength {v - g[0]:+.2f} [{np.percentile(dv, 2.5):+.2f},{np.percentile(dv, 97.5):+.2f}], "
                      f"RMSE {r - g[1]:+.3f} [{np.percentile(dr, 2.5):+.3f},{np.percentile(dr, 97.5):+.3f}])")
            say(t)
    open(f"{out}/s7s_full_year.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
