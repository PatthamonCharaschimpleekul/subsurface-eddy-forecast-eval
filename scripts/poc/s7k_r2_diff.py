"""S7k: robustness of the s7j coupling results.
  A. R^2 (share of subsurface error explained by surface error): system minus persistence (paired on the same
     profile-lead pairs; GLO12 unpaired), CI and Holm p under three resampling units (float, observed eddy x week,
     week), plus the range over leaving out each calendar month.
  B. Coupling slope dT'/deta': forecast minus Argo on the same pairs, same three units and month-out range.
  python scripts/poc/s7k_r2_diff.py data/poc2 data/poc2/obs_eddy_class.csv"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from s7_eval import holm
from common import load_profiles

rng = np.random.default_rng(0)
NB = 1000
UNITS = ["float", "eddy_week", "week"]
AI = ["glo12", "wenhai", "xihe", "glonet", "langya"]


def r2(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    return np.corrcoef(x[ok], y[ok])[0, 1] ** 2


def slope(x, y):
    ok = np.isfinite(x) & np.isfinite(y); c = np.cov(x[ok], y[ok]); return c[0, 1] / c[0, 0]


def cluster_boot(fn, units, n=NB):
    """fn(index array) -> statistic; resample clusters of `units` (array of ids per row)"""
    ids, inv = np.unique(units, return_inverse=True)
    rows = [np.flatnonzero(inv == i) for i in range(len(ids))]
    return np.array([fn(np.concatenate([rows[i] for i in rng.integers(0, len(ids), len(ids))])) for _ in range(n)])


def main(out, obs_class):
    p = pd.read_csv(f"{out}/s7j_pairs.csv")
    meta = load_profiles(out).reset_index(drop=True).merge(pd.read_csv(obs_class), on=["platform_number", "cycle_number"], how="left")
    iso = pd.to_datetime(meta.day).dt.isocalendar()
    meta["week"] = iso.year.astype(str) + "-" + iso.week.astype(str)
    meta["eddy_week"] = meta.kind_pet + "_" + meta.lon_c_pet.round().astype(str) + "_" + meta.lat_c_pet.round().astype(str) + "_" + meta.week
    meta["month"] = pd.to_datetime(meta.day).dt.month
    p = p.join(meta[["week", "eddy_week", "month"]], on="row"); p["float"] = p.platform_number
    p["de"], p["dt"] = p.eta_f - p.eta_o, p.Tf - p.To
    lines = []
    say = lambda s="": (print(s), lines.append(s))

    say("== A. R^2(subsurface error ~ surface error), system minus persistence: diff, then CI and Holm p per unit, month-out range")
    for kd in ["anticyclone", "cyclone", "both"]:
        say(f"-- {kd}")
        base = p[(p.kind == kd) | (kd == "both")].dropna(subset=["de", "dt"])
        res = {u: [] for u in UNITS}; info = []
        for s in AI:
            A = base[base.system == s]; B = base[base.system == "persistence"]
            if s != "glo12":
                m = A.merge(B[["row", "lead", "start", "de", "dt"]], on=["row", "lead", "start"], suffixes=("", "_b"))
                fn = lambda k, m=m: r2(m.de.values[k], m.dt.values[k]) - r2(m.de_b.values[k], m.dt_b.values[k])
                d0 = fn(np.arange(len(m)))
                months = [fn(np.flatnonzero(m.month.values != mo)) for mo in range(1, 13)]
                for u in UNITS:
                    bs = cluster_boot(fn, m[u].values)
                    res[u].append((*np.percentile(bs, [2.5, 97.5]), 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
                n = len(m)
            else:  # unpaired: stack both sets, resample clusters jointly
                U = pd.concat([A.assign(_a=True), B.assign(_a=False)], ignore_index=True)
                a, b = U._a.values, ~U._a.values
                fn = lambda k, U=U, a=a, b=b: r2(U.de.values[k][a[k]], U.dt.values[k][a[k]]) - r2(U.de.values[k][b[k]], U.dt.values[k][b[k]])
                d0 = fn(np.arange(len(U)))
                months = [fn(np.flatnonzero(U.month.values != mo)) for mo in range(1, 13)]
                for u in UNITS:
                    bs = cluster_boot(fn, U[u].values)
                    res[u].append((*np.percentile(bs, [2.5, 97.5]), 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
                n = len(A)
            info.append((s, n, d0, min(months), max(months), all(np.sign(x) == np.sign(d0) for x in months)))
        padj = {u: holm(np.array([r[2] for r in res[u]])) for u in UNITS}
        for i, (s, n, d0, lo_m, hi_m, keep) in enumerate(info):
            txt = "  ".join(f"{u}[{res[u][i][0]:+.2f},{res[u][i][1]:+.2f}] p={padj[u][i]:.2f}" for u in UNITS)
            say(f"   {s:7s}{'*' if s == 'glo12' else ' '} n={n:5d} {d0:+.2f}  {txt}  month-out {lo_m:+.2f}..{hi_m:+.2f} sign kept {keep}")

    say("\n== B. coupling slope dT'/deta', forecast minus Argo on the same pairs (C per cm)")
    for kd in ["anticyclone", "cyclone"]:
        say(f"-- {kd}")
        base = p[p.kind == kd].dropna(subset=["eta_o", "eta_f", "To", "Tf"])
        res = {u: [] for u in UNITS}; info = []
        for s in AI + ["persistence"]:
            m = base[base.system == s]
            fn = lambda k, m=m: slope(m.eta_f.values[k], m.Tf.values[k]) - slope(m.eta_o.values[k], m.To.values[k])
            d0 = fn(np.arange(len(m))); months = [fn(np.flatnonzero(m.month.values != mo)) for mo in range(1, 13)]
            for u in UNITS:
                bs = cluster_boot(fn, m[u].values)
                res[u].append((*np.percentile(bs, [2.5, 97.5]), 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
            info.append((s, len(m), d0, min(months), max(months)))
        padj = {u: holm(np.array([r[2] for r in res[u]])) for u in UNITS}
        for i, (s, n, d0, lo_m, hi_m) in enumerate(info):
            txt = "  ".join(f"{u}[{res[u][i][0]:+.3f},{res[u][i][1]:+.3f}] p={padj[u][i]:.2f}" for u in UNITS)
            say(f"   {s:11s} n={n:5d} {d0:+.3f}  {txt}  month-out {lo_m:+.3f}..{hi_m:+.3f}")
    open(f"{out}/s7k_r2_diff.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
