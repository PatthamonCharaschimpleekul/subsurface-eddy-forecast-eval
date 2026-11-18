"""S7k: paired test of s7j's R^2 (share of subsurface error explained by surface error), each system minus
persistence on the same profile-lead pairs (GLO12: same profile and run, unpaired lead), 95% float bootstrap, Holm.
  python scripts/poc/s7k_r2_diff.py data/poc2"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from s7_eval import holm

rng = np.random.default_rng(0)


def r2(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    return np.corrcoef(x[ok], y[ok])[0, 1] ** 2


def main(out):
    p = pd.read_csv(f"{out}/s7j_pairs.csv")
    p["de"], p["dt"] = p.eta_f - p.eta_o, p.Tf - p.To
    lines = ["R^2(subsurface error ~ surface error): system minus persistence [95% CI by float], Holm within eddy type"]
    for kd in ["anticyclone", "cyclone", "both"]:
        res = []
        for s in ["glo12", "wenhai", "xihe", "glonet", "langya"]:
            base = p[(p.kind == kd) | (kd == "both")]
            A = base[base.system == s].dropna(subset=["de", "dt"]); B = base[base.system == "persistence"].dropna(subset=["de", "dt"])
            if s != "glo12":  # paired on the same pairs
                m = A.merge(B, on=["row", "lead", "start"], suffixes=("", "_b")); A = m; B = m.rename(columns={"de_b": "de2", "dt_b": "dt2"})
                fa = lambda k: r2(A.de.values[k], A.dt.values[k]) - r2(A.de_b.values[k], A.dt_b.values[k])
                fl = A.platform_number.values; d0 = fa(np.arange(len(A)))
                ids = np.unique(fl); idx = {q: np.flatnonzero(fl == q) for q in ids}
                bs = [fa(np.concatenate([idx[q] for q in rng.choice(ids, len(ids))])) for _ in range(1000)]
            else:  # unpaired: resample floats jointly
                ids = np.unique(np.r_[A.platform_number, B.platform_number])
                ia = {q: np.flatnonzero(A.platform_number.values == q) for q in ids}; ib = {q: np.flatnonzero(B.platform_number.values == q) for q in ids}
                d0 = r2(A.de.values, A.dt.values) - r2(B.de.values, B.dt.values); bs = []
                for _ in range(1000):
                    pick = rng.choice(ids, len(ids)); ka = np.concatenate([ia[q] for q in pick]); kb = np.concatenate([ib[q] for q in pick])
                    bs.append(r2(A.de.values[ka], A.dt.values[ka]) - r2(B.de.values[kb], B.dt.values[kb]))
            bs = np.array(bs); res.append((s, len(A), d0, *np.percentile(bs, [2.5, 97.5]), 2 * min((bs <= 0).mean(), (bs >= 0).mean())))
        lines.append(f"-- {kd}")
        for r, pa in zip(res, holm(np.array([r[-1] for r in res]))):
            lines.append(f"   {r[0]:7s} - persistence{'*' if r[0] == 'glo12' else ' '} n={r[1]:5d}  {r[2]:+.2f} [{r[3]:+.2f}, {r[4]:+.2f}]  p_holm={pa:.2f}")
    open(f"{out}/s7k_r2_diff.txt", "w").write("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
