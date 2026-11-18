"""S7m: two checks on the s7j coupling results (100-400 m).
  A. Denominator effect. R^2 = 1 - Var(res)/Var(dT'), so a smoother forecast with smaller subsurface errors could
     lower R^2 without any decoupling. Report SD(dT'), R^2 and the residual SD sigma_res = SD(dT')*sqrt(1-R^2) (C)
     per system and lead group, with the difference from persistence (paired pairs; 95% float bootstrap).
  B. Where in the eddy is the subsurface anomaly lost? Eddy-mean ratios of T' and eta' (forecast / observed) by
     distance of the profile from the observed eddy centre in units of the eddy radius (core r/R < 0.5, rim 0.5-1).
  python scripts/poc/s7m_residual_core.py data/poc2 data/poc2/obs_eddy_class.csv
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles

SYS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
rng = np.random.default_rng(0)
NB = 1000


def stats(de, dt):
    sd = dt.std(); r2 = np.corrcoef(de, dt)[0, 1] ** 2
    return sd, r2, sd * np.sqrt(1 - r2)


def boot(fn, fl):
    ids = np.unique(fl); idx = {q: np.flatnonzero(fl == q) for q in ids}
    return np.array([fn(np.concatenate([idx[q] for q in rng.choice(ids, len(ids))])) for _ in range(NB)])


def main(out, obs_class):
    p = pd.read_csv(f"{out}/s7j_pairs.csv").dropna(subset=["eta_o", "eta_f", "To", "Tf"])
    meta = load_profiles(out).reset_index(drop=True).merge(pd.read_csv(obs_class), on=["platform_number", "cycle_number"], how="left")
    dx = (meta.longitude - meta.lon_c_pet) * 111.0 * np.cos(np.radians(meta.latitude)); dy = (meta.latitude - meta.lat_c_pet) * 111.0
    meta["rR"] = np.hypot(dx, dy) / meta.radius_pet
    p["rR"] = meta.rR.values[p.row]
    p["de"], p["dt"] = p.eta_f - p.eta_o, p.Tf - p.To
    p["lg"] = pd.cut(p.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"]).astype(str)
    lines = []
    say = lambda s="": (print(s), lines.append(s))

    say("== A. Subsurface error split (100-400 m): SD(dT'), R^2, residual SD (C); diff from persistence on the same pairs [95% CI by float]")
    for kd in ["anticyclone", "cyclone", "both"]:
        for lg in ["1-3", "4-6", "7-9", "all"]:
            say(f"-- {kd}, lead {lg}")
            base = p[((p.kind == kd) | (kd == "both")) & ((p.lg == lg) | (lg == "all"))]
            P = base[base.system == "persistence"][["row", "lead", "start", "de", "dt"]]
            for s in SYS:
                A = base[base.system == s]
                if s in ("persistence", "glo12"):  # glo12: no shared pairs, report alone
                    if len(A) < 30:
                        continue
                    sd, r2, sr = stats(A.de.values, A.dt.values)
                    ci = np.percentile(boot(lambda k: stats(A.de.values[k], A.dt.values[k])[2], A.platform_number.values), [2.5, 97.5])
                    say(f"   {s:11s} n={len(A):5d}  SD(dT') {sd:.2f}  R2 {r2:.2f}  sigma_res {sr:.2f} [{ci[0]:.2f},{ci[1]:.2f}]")
                    continue
                m = A.merge(P, on=["row", "lead", "start"], suffixes=("", "_p"))
                if len(m) < 30:
                    continue
                f = lambda k: np.r_[stats(m.de.values[k], m.dt.values[k]), stats(m.de_p.values[k], m.dt_p.values[k])]
                v = f(np.arange(len(m))); bs = boot(f, m.platform_number.values)
                d_sd, d_r2, d_sr = v[0] - v[3], v[1] - v[4], v[2] - v[5]
                q = lambda a: np.percentile(a, [2.5, 97.5])
                c_sd, c_r2, c_sr = q(bs[:, 0] - bs[:, 3]), q(bs[:, 1] - bs[:, 4]), q(bs[:, 2] - bs[:, 5])
                say(f"   {s:11s} n={len(m):5d}  SD(dT') {v[0]:.2f} ({d_sd:+.2f} [{c_sd[0]:+.2f},{c_sd[1]:+.2f}])  "
                    f"R2 {v[1]:.2f} ({d_r2:+.2f} [{c_r2[0]:+.2f},{c_r2[1]:+.2f}])  "
                    f"sigma_res {v[2]:.2f} ({d_sr:+.2f} [{c_sr[0]:+.2f},{c_sr[1]:+.2f}])   vs persistence")

    say("\n== B. Eddy-mean ratios forecast/observed by distance from the observed centre (r/R), point sampling, all leads")
    say("   T' = 100-400 m mean anomaly; eta' = local SSH anomaly; also regression-through-origin strength sum(TfTo)/sum(To^2)")
    for kd in ["anticyclone", "cyclone"]:
        say(f"-- {kd}")
        for s in SYS:
            txt = []
            for name, (a, b) in {"core r/R<0.5": (0, 0.5), "rim 0.5-1": (0.5, 1.01)}.items():
                g = p[(p.kind == kd) & (p.system == s) & (p.rR >= a) & (p.rR < b)]
                fl = g.platform_number.values
                fn = lambda k: np.r_[g.Tf.values[k].mean() / g.To.values[k].mean(), g.eta_f.values[k].mean() / g.eta_o.values[k].mean()]
                v = fn(np.arange(len(g))); ci = np.percentile(boot(fn, fl), [2.5, 97.5], axis=0)
                txt.append(f"{name} n={len(g):4d}: T {v[0]:.2f} [{ci[0][0]:.2f},{ci[1][0]:.2f}] eta {v[1]:.2f} [{ci[0][1]:.2f},{ci[1][1]:.2f}]")
            g = p[(p.kind == kd) & (p.system == s)]
            thr = (g.Tf * g.To).sum() / (g.To ** 2).sum()
            say(f"   {s:11s} " + " | ".join(txt) + f" | all: T mean ratio {g.Tf.mean() / g.To.mean():.2f}, through-origin {thr:.2f}, "
                f"SD ratio T {g.Tf.std() / g.To.std():.2f} eta {g.eta_f.std() / g.eta_o.std():.2f}")
    open(f"{out}/s7m_residual_core.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
