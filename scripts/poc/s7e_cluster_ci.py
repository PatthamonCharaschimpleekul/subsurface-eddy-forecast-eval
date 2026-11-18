"""S7e: are the slope differences robust when profiles are not independent?
s7_eval resamples floats. Profiles from different floats inside the same eddy in the same week share one forecast
error, so the float bootstrap can make CIs too narrow. Here the same slope differences are resampled by
  float      (reproduces s7_eval, sanity check)
  eddy-week  observed eddy (polarity + centre on a 1 deg grid) x ISO week of the profile
  week       ISO week of the profile (all eddies of a week together; most conservative)
Reads s7_eval_pairs.csv (band_* columns) and obs_eddy_class.csv.

  python scripts/poc/s7e_cluster_ci.py data/poc2 data/poc2/obs_eddy_class.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles
from s7_eval import holm

rng = np.random.default_rng(0)
NB = 2000


def slope(sxy, sxx):
    return sxy / sxx


def boot_diff(df, a_col, b_col, cl, paired):
    """Slope(a) - slope(b) with a cluster bootstrap. df rows: band_obs, a_col/b_col values, cluster id cl."""
    ids, inv = np.unique(df[cl].values, return_inverse=True)
    sums = lambda col, w: np.bincount(inv, weights=w, minlength=len(ids))
    bo = df.band_obs.values
    xa, xb = df[a_col].values, df[b_col].values
    wa, wb = (np.ones(len(df)), np.ones(len(df))) if paired else (df._a.values * 1.0, 1.0 - df._a.values)
    Sxa, Sxxa = sums(None, bo * xa * wa), sums(None, bo * bo * wa)
    Sxb, Sxxb = sums(None, bo * xb * wb), sums(None, bo * bo * wb)
    d0 = Sxa.sum() / Sxxa.sum() - Sxb.sum() / Sxxb.sum()
    pick = rng.integers(0, len(ids), (NB, len(ids)))
    cnt = np.stack([np.bincount(p, minlength=len(ids)) for p in pick])
    d = cnt @ Sxa / (cnt @ Sxxa) - cnt @ Sxb / (cnt @ Sxxb)
    return d0, np.nanpercentile(d, 2.5), np.nanpercentile(d, 97.5), 2 * min(np.mean(d <= 0), np.mean(d >= 0)), len(ids)


def main(out, obs_class):
    pairs = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    meta = load_profiles(out).reset_index(drop=True)
    cls = pd.read_csv(obs_class)
    meta = meta.merge(cls, on=["platform_number", "cycle_number"], how="left")
    assert len(meta) == len(load_profiles(out))
    iso = pd.to_datetime(meta.day).dt.isocalendar()
    meta["week"] = iso.year.astype(str) + "-" + iso.week.astype(str)
    meta["eddy_week"] = meta.kind_pet + "_" + meta.lon_c_pet.round().astype(str) + "_" + meta.lat_c_pet.round().astype(str) + "_" + meta.week
    pairs = pairs.join(meta[["week", "eddy_week"]], on="row")
    pairs["float"] = pairs.platform_number

    comps = [(a, b) for a in ["wenhai", "xihe", "glonet", "langya"] for b in ["glo12", "persistence"]] + [("glo12", "persistence")]
    rows = []
    for kd in ["anticyclone", "cyclone"]:
        for lg in ["all", "7-9"]:
            for samp in ["point", "shifted"]:
                col = f"band_{samp}"
                for cl in ["float", "eddy_week", "week"]:
                    res = []
                    for a_, b_ in comps:
                        P = pairs[(pairs.kind == kd) & ((pairs.lead >= 7) if lg != "all" else True)]
                        if samp == "shifted":
                            P = P[P.matched]
                        A_, B_ = P[P.system == a_], P[P.system == b_]
                        mm = A_.merge(B_, on=["platform_number", "lead", "row"], suffixes=("", "_b"))
                        if len(mm) >= 10:  # paired, as in s7_eval
                            mm = mm.dropna(subset=["band_obs", col, col + "_b"])
                            r = boot_diff(mm, col, col + "_b", cl, True); tag = b_
                        else:  # GLO12: unpaired, both sets in one frame, clusters resampled jointly
                            U = pd.concat([A_.assign(_a=True), B_.assign(_a=False)]).dropna(subset=["band_obs", col])
                            U["_va"], U["_vb"] = U[col], U[col]
                            r = boot_diff(U, "_va", "_vb", cl, False); tag = b_ + "*"
                        res.append([a_, tag, *r])
                    padj = holm(np.array([r[5] for r in res]))
                    for r, pa in zip(res, padj):
                        rows.append(dict(kind=kd, leads=lg, sampling=samp, cluster=cl, a=r[0], b=r[1], diff=r[2],
                                         lo=r[3], hi=r[4], p_holm=pa, n_clusters=r[6]))
    R = pd.DataFrame(rows)
    R.to_csv(f"{out}/s7e_cluster_ci.csv", index=False)
    lines = ["Slope difference a - b with 95% CI and Holm p under three cluster choices (* = unpaired)", ""]
    for k, g in R.groupby(["kind", "leads", "sampling"], sort=False):
        lines.append(f"-- {k[0]}, lead {k[1]}, {k[2]}")
        for (a_, b_), h in g.groupby(["a", "b"], sort=False):
            h = h.set_index("cluster")
            lines.append(f"   {a_:7s} - {b_:12s} {h.loc['float', 'diff']:+.2f}  " + "  ".join(
                f"{c}[{h.loc[c, 'lo']:+.2f},{h.loc[c, 'hi']:+.2f}] p={h.loc[c, 'p_holm']:.2f} (k={h.loc[c, 'n_clusters']})"
                for c in ["float", "eddy_week", "week"]))
    open(f"{out}/s7e_cluster_ci.txt", "w").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
