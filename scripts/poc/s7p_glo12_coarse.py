"""S7p: is GLONET's behaviour a resolution artefact? GLO12-coarse = GLO12 block-averaged to 1/4 deg and cut to
GLONET's depth levels, then put through the same tests.
  A. Steric test (s7n) for glo12c in both regions, paired with GLO12 and GLONET by run. Also, for every system, how
     much the fields move during the forecast: RMS change from day 1 to day 7 of high-passed zos', steric height h'
     and 100-400 m mean T' (checks whether LangYa's interior is near-persistent like its SSH).
  B. Argo (s7 point sampling, 100-400 m, same reference): strength (through origin) and core/rim T ratios for
     GLO12, GLO12-coarse and GLONET on the same profiles; 95% float bootstrap.
  python scripts/poc/s7p_glo12_coarse.py data/poc2 data/poc2/obs_eddy_class.csv
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles, DEPTHS
from s5_extract import unpack, pack, T_SCALE, Z_SCALE
from s5b_steric_extract import S_SCALE, S_OFFSET
from s6_forecast_eddies import to_quarter_degree
from s7n_steric import field_metrics
from s7_eval import build_pairs
from s7_metrics import climatology_at, background

GLONET_Z = np.array([0.494, 47.37, 92.33, 155.85, 222.48, 318.13, 380.21, 453.94, 541.09])
SYSTEMS = ["glo12", "glo12c", "wenhai", "xihe", "glonet", "langya"]
BAND = (DEPTHS >= 100) & (DEPTHS <= 400)
rng = np.random.default_rng(0)


def coarse(F, depth, lat, lon):
    """(t, z, y, x) or (t, y, x) -> 1/4 deg block means; 3-D fields cut to the GLONET levels present in `depth`."""
    if F.ndim == 4:
        k = [int(np.argmin(np.abs(depth - z))) for z in GLONET_Z if np.min(np.abs(depth - z)) < 1.0]
        F, depth = F[:, k], depth[k]
    flat = F.reshape(-1, *F.shape[-2:])
    out = []
    for f in flat:
        q, la, lo = to_quarter_degree(f, lat, lon); out.append(q)
    return np.array(out).reshape(*F.shape[:-2], *out[0].shape), depth, la, lo


def part_a(out, sub):
    rows = []
    for s in SYSTEMS:
        for f in sorted(glob.glob(f"{out}/{sub}/{'glo12' if s == 'glo12c' else s}_*.npz")):
            m = np.load(f); d, la, lo = m["depth"], m["lat"], m["lon"]
            T, S, Z = unpack(m["T"], T_SCALE), unpack(m["S"], S_SCALE) + S_OFFSET, unpack(m["zos"], Z_SCALE)
            if s == "glo12c":
                (T, dT, laT, loT), (S, _, _, _), (Z, _, _, _) = coarse(T, d, la, lo), coarse(S, d, la, lo), coarse(Z, d, la, lo)
                d, la, lo = dT, laT, loT
            Fk = [field_metrics(T[k], S[k], Z[k], d, la, lo) for k in range(2)]
            for k in range(2):
                z, h = Fk[k]["zos"], Fk[k]["h"]; ok = np.isfinite(z) & np.isfinite(h)
                r = np.corrcoef(z[ok], h[ok])[0, 1]
                rows.append(dict(system=s, start=os.path.basename(f).split("_")[1][:8], k=k, unexplained=100 * (1 - r ** 2),
                                 r=r, amp=h[ok].std() / z[ok].std(), n_levels=len(d)))
            ch = {v: np.sqrt(np.nanmean((Fk[1][v] - Fk[0][v]) ** 2)) for v in ("zos", "h", "T")}
            rows.append(dict(system=s, start=os.path.basename(f).split("_")[1][:8], k=-1, d_zos=ch["zos"], d_h=ch["h"], d_T=ch["T"]))
        print(sub, s, "done", flush=True)
    return pd.DataFrame(rows)


def paired(R, s, ref, c, k):
    a = R[(R.system == s) & (R.k == k)].set_index("start")[c]; g = R[(R.system == ref) & (R.k == k)].set_index("start")[c]
    d = (a - g).dropna(); b = [d.sample(len(d), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(2000)]
    return a.mean(), d.mean(), np.percentile(b, 2.5), np.percentile(b, 97.5)


def main(out, obs_class):
    lines = []; say = lambda x="": (print(x), lines.append(x))
    say("== A. Steric test with GLO12-coarse (1/4 deg, GLONET levels); diff [95% CI over runs]")
    for sub, reg in [("steric", "Kuroshio Extension"), ("steric_gs", "Gulf Stream")]:
        R = part_a(out, sub); R.to_csv(f"{out}/s7p_steric_{reg.split()[0].lower()}.csv", index=False)
        W = R[R.k >= 0].pivot_table(index=["system", "start"], columns="k", values="unexplained"); drift = (W[1] - W[0]).rename("drift").reset_index()
        drift["k"] = 9; R2 = pd.concat([R, drift])
        say(f"-- {reg} (levels used: glo12 {R[R.system == 'glo12'].n_levels.max():.0f}, glo12c {R[R.system == 'glo12c'].n_levels.max():.0f})")
        for s in SYSTEMS:
            txt = []
            for c, k, lab in [("unexplained", 0, "day1 %"), ("unexplained", 1, "day7 %"), ("drift", 9, "drift d1->d7"), ("r", 1, "r day7"), ("amp", 1, "amp day7")]:
                v, dd, lo, hi = paired(R2, s, "glo12", c, k)
                txt.append(f"{lab} {v:.3f}" + ("" if s == "glo12" else f" ({dd:+.3f} [{lo:+.3f},{hi:+.3f}])"))
            if s == "glonet":
                v, dd, lo, hi = paired(R2, "glonet", "glo12c", "drift", 9); txt.append(f"drift vs glo12c {dd:+.2f} [{lo:+.2f},{hi:+.2f}]")
            say(f"   {s:7s} " + " | ".join(txt))
        say("   RMS change day1->day7 (LangYa day 6) of high-passed fields: zos' (cm), steric h' (cm), 100-400 m T' (C)")
        for s in SYSTEMS:
            g = R[(R.system == s) & (R.k == -1)]
            say(f"   {s:7s} zos' {100 * g.d_zos.mean():.2f}  h' {100 * g.d_h.mean():.2f}  T' {g.d_T.mean():.3f}")

    say("\n== B. Argo, point sampling, 100-400 m: GLO12 vs GLO12-coarse vs GLONET on the same profiles (all leads)")
    os.makedirs(f"{out}/coarse/fc", exist_ok=True)
    for f in sorted(glob.glob(f"{out}/fc/glo12_*.npz")):
        g = f"{out}/coarse/fc/{os.path.basename(f)}"
        if not os.path.exists(g):
            m = np.load(f)
            T, d, la, lo = coarse(unpack(m["T"], T_SCALE), m["depth"], m["lat"], m["lon"])
            Z = coarse(unpack(m["zos"], Z_SCALE), m["depth"], m["lat"], m["lon"])[0]
            np.savez_compressed(g, T=pack(T, T_SCALE), zos=pack(Z, Z_SCALE), times=m["times"], depth=d, lat=la, lon=lo)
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
    P = []
    for name, src, sysn in [("glo12", out, "glo12"), ("glo12c", f"{out}/coarse", "glo12"), ("glonet", out, "glonet")]:
        pr, Tp, _, _ = build_pairs(src, meta, obs, eddies, systems=[sysn])
        keep = (pr.lead >= 1).values; pr, Tp = pr[keep].reset_index(drop=True), Tp[keep]
        Tp[:, (DEPTHS < 100) | (DEPTHS > 450)] = np.nan
        A = Tp - C[pr.row.values]; pr["Tf"] = np.nanmean(A[:, BAND], 1)
        pr["To"] = np.nanmean((Tobs - C)[pr.row.values][:, BAND], 1); pr["system"] = name; P.append(pr)
    P = pd.concat(P).dropna(subset=["Tf", "To"])
    pos = meta.merge(cls, on=["platform_number", "cycle_number"], how="left")
    rR = np.hypot((pos.longitude - pos.lon_c_pet) * 111.0 * np.cos(np.radians(pos.latitude)), (pos.latitude - pos.lat_c_pet) * 111.0) / pos.radius_pet
    P["rR"] = rR.values[P.row.values]
    P.to_csv(f"{out}/s7p_argo_pairs.csv", index=False)
    part_b_stats(P, say)
    open(f"{out}/s7p_glo12_coarse.txt", "w").write("\n".join(lines))


def part_b_stats(P, say):
    """GLO12 and GLO12-coarse share every pair (paired); GLONET has its own pairs (its initial date is one day
    earlier), so it is compared through a float bootstrap that resamples the same floats for all three."""
    q = lambda a: np.percentile(a, [2.5, 97.5])
    for kd in ["anticyclone", "cyclone"]:
        say(f"-- {kd}")
        G = {s: P[(P.system == s) & (P.kind == kd)] for s in ("glo12", "glo12c", "glonet")}
        ids = np.unique(np.concatenate([g.platform_number.values for g in G.values()]))
        ix = {s: {f: np.flatnonzero(g.platform_number.values == f) for f in ids} for s, g in G.items()}
        parts = {"all": (0, 9), "core r/R<0.5": (0, 0.5), "rim 0.5-1": (0.5, 1.0)}
        def stat(sel):
            o = []
            for lo, hi in parts.values():
                for s in ("glo12", "glo12c", "glonet"):
                    x = G[s].iloc[sel[s]]; x = x[(x.rR >= lo) & (x.rR < hi + 1e-9)] if hi < 9 else x
                    o += [(x.Tf * x.To).sum() / (x.To ** 2).sum(), x.Tf.mean() / x.To.mean()]
            return np.array(o)
        v = stat({s: np.arange(len(g)) for s, g in G.items()})
        bs = []
        for _ in range(1000):
            pick = rng.choice(ids, len(ids))
            bs.append(stat({s: np.concatenate([ix[s][f] for f in pick]) for s in G}))
        bs = np.array(bs)
        for p_i, pname in enumerate(parts):
            for m_i, mname in enumerate(["strength", "mean ratio"]):
                a, b, c = (p_i * 6 + k * 2 + m_i for k in range(3))
                c1, c2 = q(bs[:, b] - bs[:, a]), q(bs[:, c] - bs[:, b])
                say(f"   {pname:13s} {mname:10s} glo12 {v[a]:.2f}  glo12c {v[b]:.2f} (coarse-full {v[b] - v[a]:+.2f} "
                    f"[{c1[0]:+.2f},{c1[1]:+.2f}])  glonet {v[c]:.2f} (glonet-coarse {v[c] - v[b]:+.2f} [{c2[0]:+.2f},{c2[1]:+.2f}])")


if __name__ == "__main__":
    main(*sys.argv[1:3])
