"""S7q: do surface and subsurface evaluations rank the forecast systems the same way?
Fixed before computing (docs/RESULTS_2024.md, "Surface vs subsurface ranking"):
  pairs   in-eddy Argo profiles, leads 1-7 days on the AI clock (so LangYa is included), and only profile x run x
          valid-day keys that exist for all five systems and persistence, so every metric uses identical pairs
  surface (truth: DUACS)  S1 RMSE of eddy-scale sea level eta' at the profile (cm)      lower is better
                          S2 share of observed eddies matched by a forecast eddy          higher
                          S3 |1 - surface amplitude ratio| (sum fc / sum obs, matched)    lower
                          S4 mean centre distance, matched eddies (km)                    lower
  subsurface (truth: Argo) U1 |1 - strength| (through-origin slope, 100-400 m)            lower
                          U2 |1 - heat content ratio| (sum T'f / sum T'o, 100-400 m)      lower
                          U3 RMSE of the 100-400 m profile (C)                           lower
                          U4 win rate against persistence (same profile, run, day)       higher
  ranking  rank the five systems on each metric (1 = best), average the four ranks of each view; done per eddy
           type and for all eddies (metric = mean of the anticyclone and cyclone values)
  'differ' the best system differs between the views, or the 95% interval of Kendall's tau between the two
           mean-rank orders includes zero. Uncertainty: 1000 float bootstrap resamples.
  python scripts/poc/s7q_surface_vs_subsurface.py data/poc2 [same-day | equal-lead | four-1-9]
"""
import os, sys
import numpy as np, pandas as pd
from scipy.stats import kendalltau, rankdata

SYS = ["glo12", "wenhai", "xihe", "glonet", "langya"]
LAB = {"glo12": "GLO12", "wenhai": "WenHai", "xihe": "XiHe", "glonet": "GLONET", "langya": "LangYa"}
SURF, SUB = ["S1", "S2", "S3", "S4"], ["U1", "U2", "U3", "U4"]
HIGHER = {"S2", "U4"}
NB = 1000
rng = np.random.default_rng(0)


def keyed(df):
    """valid day and lead on the AI clock (GLO12 runs start one day later than the AI runs of the same week)"""
    df = df.copy(); df["start"] = pd.to_datetime(df.start)
    ic = df.start - pd.to_timedelta(np.where(df.system == "glo12", 0, 1), "D")
    df["valid"] = ic + pd.to_timedelta(df.lead, "D"); df["ai_lead"] = (df.valid - df.start).dt.days + 1
    return df


def load(out, lead_col="ai_lead", leads=(1, 7), paired=True):
    P = keyed(pd.read_csv(f"{out}/s7_eval_pairs.csv"))
    pr = np.load(f"{out}/s7_eval_profiles.npz"); D = pr["depths"]; Z = (D >= 100) & (D <= 400)
    assert len(pr["Ao"]) == len(P)
    P["err2"] = np.nanmean((pr["Ap"][:, Z] - pr["Ao"][:, Z]) ** 2, axis=1)
    J = keyed(pd.read_csv(f"{out}/s7j_pairs.csv"))
    key = ["row", "start", "valid"]
    P = P.merge(J[["system"] + key + ["eta_o", "eta_f"]], on=["system"] + key, how="left")
    per = P[P.system == "persistence"].dropna(subset=["err2"]).set_index(key).err2.rename("err2_p")  # before the lead cut
    P = P[(P.kind != "outside") & P[lead_col].between(*leads)].dropna(subset=["band_obs", "band_point", "err2"])
    P = P[P.system.isin(SYS)].join(per, on=key, how="inner")   # win rate: persistence on the same valid day
    if paired:
        full = P.groupby(key).system.nunique(); full = full[full == len(SYS)].index   # keys present for every system
        P = P.set_index(key).loc[full].reset_index()
    P["win"] = np.where(P.err2 < P.err2_p, 1.0, np.where(P.err2 == P.err2_p, 0.5, 0.0))
    return P


def float_sums(P):
    """per (kind, system, float) additive sums from which every metric is a ratio of sums"""
    g = P.assign(m=P.matched.astype(float), e2=(P.eta_f - P.eta_o) ** 2, ne=P.eta_o.notna().astype(float),
                 fa=np.where(P.matched, P.fc_amp_m, 0.0), oa=np.where(P.matched, P.obs_amp_m, 0.0),
                 ce=np.where(P.matched, P.centre_err_km, 0.0), of=P.band_obs * P.band_point, oo=P.band_obs ** 2,
                 one=1.0)
    g["e2"] = g.e2.fillna(0.0)
    cols = ["one", "m", "e2", "ne", "fa", "oa", "ce", "of", "oo", "band_point", "band_obs", "err2", "win"]
    return g.groupby(["kind", "system", "platform_number"])[cols].sum()


def metrics(S):
    """S: sums with the cols of float_sums (any leading shape) -> dict of metric arrays"""
    c = lambda k: S[..., COLS.index(k)]
    return {"S1": np.sqrt(c("e2") / c("ne")),
            "S2": c("m") / c("one"), "S3": np.abs(1 - c("fa") / c("oa")), "S4": c("ce") / c("m"),
            "U1": np.abs(1 - c("of") / c("oo")), "U2": np.abs(1 - c("band_point") / c("band_obs")),
            "U3": np.sqrt(c("err2") / c("one")), "U4": c("win") / c("one")}


COLS = ["one", "m", "e2", "ne", "fa", "oa", "ce", "of", "oo", "band_point", "band_obs", "err2", "win"]


def view_ranks(M, names):
    """M: dict metric -> (..., n_sys); returns per-metric ranks and the mean rank of the view (1 = best)"""
    R = {k: rankdata(-M[k] if k in HIGHER else M[k], axis=-1) for k in names}
    return R, np.mean([R[k] for k in names], axis=0)


VARIANTS = {  # name: systems, lead column, lead range, identical pairs
    "same-day": (["glo12", "wenhai", "xihe", "glonet", "langya"], "ai_lead", (1, 7), True),
    # main design: identical profile x run x valid day for all; GLO12 then has one day more data (AI leads 2-7,
    # GLO12 1-6), because AI lead 1 is GLO12 lead 0, which is never scored
    "equal-lead": (["glo12", "wenhai", "xihe", "glonet", "langya"], "lead", (1, 7), False),
    # equal information age: each system at its own leads 1-7 (profile sets differ slightly between systems)
    "four-1-9": (["glo12", "wenhai", "xihe", "glonet"], "lead", (1, 9), False)}   # without the near-static LangYa


def main(out, variant="same-day"):
    global SYS
    SYS, lead_col, leads, paired = VARIANTS[variant]; tag = "" if variant == "same-day" else "_" + variant
    P = load(out, lead_col, leads, paired); F = float_sums(P)
    floats = np.unique(P.platform_number); fi = {f: i for i, f in enumerate(floats)}
    W = rng.multinomial(len(floats), np.full(len(floats), 1 / len(floats)), size=NB).astype(float)  # (NB, nfloat)
    lines = []; say = lambda s="": (print(s), lines.append(s))
    say(f"Surface vs subsurface ranking, variant {variant}: leads {leads} on the {lead_col} clock, identical pairs {paired}; "
        f"{len(P)} pairs, {len(floats)} floats. Lead ranges used: " +
        ", ".join(f"{LAB[s]} {P[P.system == s].lead.min()}-{P[P.system == s].lead.max()}" for s in SYS))
    res, rows = {}, []
    for kd in ["anticyclone", "cyclone"]:
        X = np.zeros((len(SYS), len(floats), len(COLS)))
        for j, s in enumerate(SYS):
            g = F.loc[(kd, s)]; X[j, [fi[f] for f in g.index]] = g[COLS].values
        res[kd] = (metrics(X.sum(1)), metrics(np.einsum("bf,sfc->bsc", W, X)))   # point, bootstrap (NB, n_sys)
    res["all eddies"] = tuple({k: (res["anticyclone"][i][k] + res["cyclone"][i][k]) / 2 for k in SURF + SUB} for i in (0, 1))
    for kd, (pt, bs) in res.items():
        say(f"\n== {kd}")
        say("   " + "".join(f"{LAB[s]:>9s}" for s in SYS) + "   (metric values; rank in brackets)")
        Rs, ms = view_ranks(pt, SURF); Ru, mu = view_ranks(pt, SUB)
        for k in SURF + SUB:
            R = Rs if k in SURF else Ru
            say(f"   {k} " + "".join(f"{pt[k][j]:6.3f}({R[k][j]:.0f})" for j in range(len(SYS))))
        say(f"   surface mean rank    " + "  ".join(f"{LAB[s]} {ms[j]:.2f}" for j, s in enumerate(SYS)))
        say(f"   subsurface mean rank " + "  ".join(f"{LAB[s]} {mu[j]:.2f}" for j, s in enumerate(SYS)))
        tau = kendalltau(ms, mu).statistic
        _, bms = view_ranks(bs, SURF); _, bmu = view_ranks(bs, SUB)
        btau = np.array([kendalltau(a, b).statistic for a, b in zip(bms, bmu)]); btau = btau[np.isfinite(btau)]
        lo, hi = np.percentile(btau, [2.5, 97.5])
        best_s, best_u = SYS[int(np.argmin(ms))], SYS[int(np.argmin(mu))]
        same_best = np.mean(np.argmin(bms, 1) == np.argmin(bmu, 1))
        differ = (best_s != best_u) or (lo <= 0 <= hi)
        say(f"   Kendall tau {tau:+.2f} [{lo:+.2f}, {hi:+.2f}]; best surface {LAB[best_s]}, best subsurface {LAB[best_u]}; "
            f"same best system in {100 * same_best:.0f}% of resamples -> {'DIFFER' if differ else 'agree'} (pre-set rule)")
        say("   P(rank 1) surface / subsurface: " + "  ".join(
            f"{LAB[s]} {np.mean(np.argmin(bms, 1) == j):.2f}/{np.mean(np.argmin(bmu, 1) == j):.2f}" for j, s in enumerate(SYS)))
        for j, s in enumerate(SYS):
            rows.append(dict(kind=kd, system=s, surface_mean_rank=ms[j], subsurface_mean_rank=mu[j],
                             surface_rank=rankdata(ms)[j], subsurface_rank=rankdata(mu)[j], tau=tau, tau_lo=lo, tau_hi=hi,
                             **{k: pt[k][j] for k in SURF + SUB}))
    pd.DataFrame(rows).to_csv(f"{out}/s7q_ranks{tag}.csv", index=False)
    open(f"{out}/s7q_surface_vs_subsurface{tag}.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    main(*sys.argv[1:3])
