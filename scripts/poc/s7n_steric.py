"""S7n: steric consistency. Does each forecast's own sea surface height agree with the steric height of its own
temperature and salinity? In a hydrostatic model eddy-scale SSH is mostly steric; an AI model that predicts zos, T and S
as separate outputs need not keep them consistent.
For every stored field (s5b: 13 runs x 2 valid days per system):
  h  = steric height of the 0-541 m column = (1/g) * integral of specific volume anomaly dp (TEOS-10), columns that
       reach 541 m only (all systems have a level at 541 m, so every system is truncated the same way)
  hT = thermosteric part (salinity held at the box-mean profile), hS = halosteric part (temperature held at the mean)
  all fields block-averaged to 1/4 deg, then the same Gaussian high-pass as s7j (sigma 130 km) for zos, h, hT, hS.
Per field: correlation r(zos', h'), regression slope of h' on zos' (with intercept), slopes of hT' and hS' on zos',
and the share of zos' variance not explained by h' (1 - r^2); all points and eddy points (|zos'| > 5 cm).
Systems are compared with GLO12 on the same runs (paired by run, bootstrap over the 13 runs).
Also the T-S relation: slope and correlation of the 100-400 m mean S' on T' (high-passed) at eddy points.
  python scripts/poc/s7n_steric.py data/poc2            (Kuroshio Extension)
  python scripts/poc/s7n_steric.py data/poc2 steric_gs  (Gulf Stream)
"""
import glob, os, sys
import numpy as np, pandas as pd, gsw
sys.path.insert(0, os.path.dirname(__file__))
from s5_extract import unpack, T_SCALE, Z_SCALE
from s5b_steric_extract import S_SCALE, S_OFFSET
from s6_forecast_eddies import to_quarter_degree
from s7j_ssh_heat import highpass

SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya"]
H = 541.5
G = 9.81
rng = np.random.default_rng(0)


def steric(SA, CT, p, dp):
    """steric height (m) of each column from specific volume anomaly; SA, CT (z, y, x)"""
    return np.sum(gsw.specvol_anom_standard(SA, CT, p) * dp[:, None, None], axis=0) / G


def field_metrics(Tk, Sk, Zk, depth, lat, lon):
    keep = depth <= H; z = depth[keep]; Tk, Sk = Tk[keep], Sk[keep]
    p = gsw.p_from_z(-z[:, None], lat[None, :])[:, :, None] * np.ones((1, 1, len(lon)))      # dbar (z, y, x)
    SA = gsw.SA_from_SP(Sk, p, lon[None, None, :], lat[None, :, None]); CT = gsw.CT_from_pt(SA, Tk)
    edges = np.r_[0.0, 0.5 * (z[1:] + z[:-1]), z[-1]]; dp = np.diff(edges) * 1.0e4 * 1.0   # Pa, ~1 dbar per m
    full = np.isfinite(SA).all(0) & np.isfinite(CT).all(0)
    SAr, CTr = np.nanmean(np.where(full, SA, np.nan), axis=(1, 2)), np.nanmean(np.where(full, CT, np.nan), axis=(1, 2))
    h = steric(SA, CT, p, dp); hT = steric(SAr[:, None, None] + 0 * SA, CT, p, dp); hS = steric(SA, CTr[:, None, None] + 0 * CT, p, dp)
    band = (z >= 100) & (z <= 400)
    Tm, Sm = np.nanmean(CT[band], 0), np.nanmean(SA[band], 0)
    out = {}
    for name, f in (("zos", Zk), ("h", h), ("hT", hT), ("hS", hS), ("T", Tm), ("S", Sm)):
        f = np.where(full, f, np.nan)
        q, la, lo = to_quarter_degree(f, lat, lon)
        out[name] = highpass(q, la, lo)
    return out


def regress(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]; c = np.cov(x, y)
    return c[0, 1] / c[0, 0], c[0, 1] / np.sqrt(c[0, 0] * c[1, 1]), ok.sum()


def main(out, subdir="steric"):
    rows = []
    for system in SYSTEMS:
        for f in sorted(glob.glob(f"{out}/{subdir}/{system}_*.npz")):
            start = pd.Timestamp(os.path.basename(f).split("_")[1][:8]); m = np.load(f)
            T, S, Z = unpack(m["T"], T_SCALE), unpack(m["S"], S_SCALE) + S_OFFSET, unpack(m["zos"], Z_SCALE)
            for k in range(T.shape[0]):
                F = field_metrics(T[k], S[k], Z[k], m["depth"], m["lat"], m["lon"])
                for sub, mask in (("all", np.isfinite(F["zos"])), ("eddy", np.abs(F["zos"]) > 0.05)):
                    zz = np.where(mask, F["zos"], np.nan)
                    b, r, n = regress(zz, F["h"]); bT = regress(zz, F["hT"])[0]; bS = regress(zz, F["hS"])[0]
                    bts, rts, _ = regress(np.where(mask, F["T"], np.nan), F["S"])
                    rows.append(dict(system=system, start=start.date(), k=k, sub=sub, n=n, r=r, slope=b, thermo=bT, halo=bS,
                                     unexplained=1 - r ** 2, ts_slope=bts, ts_r=rts))
        print(system, "done", flush=True)
    R = pd.DataFrame(rows); tag = "" if subdir == "steric" else subdir.replace("steric", ""); R.to_csv(f"{out}/s7n_steric_fields{tag}.csv", index=False)

    lines = ["Steric consistency: forecast zos' vs steric height h' of its own T,S (0-541 m), 1/4 deg, high-passed (sigma 130 km).",
             "Mean over 13 runs x 2 valid days [95% CI, bootstrap over runs]; diff = system minus GLO12 on the same runs.", ""]
    stat = lambda d, c: d.groupby("start")[c].mean()
    for sub in ["all", "eddy"]:
        lines.append(f"-- {sub} points" + (" (|zos'| > 5 cm)" if sub == "eddy" else ""))
        g0 = R[(R.system == "glo12") & (R["sub"] == sub)]
        for s in SYSTEMS:
            g = R[(R.system == s) & (R["sub"] == sub)]
            txt = []
            for c in ["r", "slope", "thermo", "halo", "unexplained", "ts_slope", "ts_r"]:
                a = stat(g, c); v = a.mean()
                bs = [a.sample(len(a), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(1000)]
                t = f"{c} {v:+.3f} [{np.percentile(bs, 2.5):+.3f},{np.percentile(bs, 97.5):+.3f}]"
                if s != "glo12":
                    d = (a - stat(g0, c)).dropna()
                    bd = [d.sample(len(d), replace=True, random_state=int(rng.integers(1e9))).mean() for _ in range(1000)]
                    t += f" (diff {d.mean():+.3f} [{np.percentile(bd, 2.5):+.3f},{np.percentile(bd, 97.5):+.3f}])"
                txt.append(t)
            lines.append(f"   {s:7s} n_fields={len(g):3d}  " + "  ".join(txt))
        lines.append("   by valid day (k=0: start+1, k=1: start+7, LangYa start+6): r")
        for s in SYSTEMS:
            g = R[(R.system == s) & (R["sub"] == sub)]
            lines.append(f"     {s:7s} " + "  ".join(f"k={k}: r {g[g.k == k].r.mean():.3f} slope {g[g.k == k].slope.mean():.3f}" for k in (0, 1)))
    open(f"{out}/s7n_steric{tag}.txt", "w").write("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
