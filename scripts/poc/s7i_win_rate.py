"""S7i: win rate, "how often is a forecast closer to the Argo profile than another one?"
Error of one forecast at one profile = RMSE of temperature over 100-400 m (point sampling, what a user gets there).
  A. Each system vs persistence on the same profile and lead (paired; GLO12 matched by run and valid day, so its own
     lead is one day shorter, see s7_eval). Win rate with 95% CI by float bootstrap; 50% = no better than persistence.
  B. Which system is closest: for each profile, run and valid day where all six forecasts exist (AI lead 2-7, since
     GLO12 lead 0 is not scored and LangYa stops at 7 days), share of profiles each one is closest.
Reads s7_eval_pairs.csv and s7_eval_profiles.npz.   python scripts/poc/s7i_win_rate.py data/poc2
"""
import sys
import numpy as np, pandas as pd

SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
rng = np.random.default_rng(0)
NB = 1000


def boot_share(win, fl):
    """mean of win (0/1/0.5) with float bootstrap percentiles"""
    ids, inv = np.unique(fl, return_inverse=True)
    s, n = np.bincount(inv, weights=win, minlength=len(ids)), np.bincount(inv, minlength=len(ids)).astype(float)
    cnt = np.stack([np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)) for _ in range(NB)])
    return win.mean(), np.percentile(cnt @ s / (cnt @ n), [2.5, 97.5])


def main(out):
    pairs = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    P = np.load(f"{out}/s7_eval_profiles.npz"); D = P["depths"]; Z = (D >= 100) & (D <= 400)
    assert len(P["Ao"]) == len(pairs)
    pairs["err"] = np.sqrt(np.nanmean((P["Ap"][:, Z] - P["Ao"][:, Z]) ** 2, axis=1))
    pairs["start"] = pd.to_datetime(pairs.start)
    ic = pairs.start - pd.to_timedelta(np.where(pairs.system == "glo12", 0, 1), "D")
    pairs["valid"] = ic + pd.to_timedelta(pairs.lead, "D")
    pairs["ai_lead"] = (pairs.valid - (pairs.start - pd.Timedelta(days=1))).dt.days  # lead on the AI clock
    pairs = pairs.dropna(subset=["err"])
    lines = []
    say = lambda s="": (print(s), lines.append(s))

    say("== A. WIN RATE vs persistence: share of profiles where the system is closer to Argo (100-400 m RMSE)")
    say("   (same profile, run and valid day; leads on the AI clock; ties count half) [95% CI by float]")
    key = ["row", "start", "valid"]
    per = pairs[pairs.system == "persistence"].set_index(key).err.rename("err_p")
    rows = []
    for kd in ["anticyclone", "cyclone", "outside"]:
        for lg, (l0, l1) in {"1-3": (1, 3), "4-6": (4, 6), "7-9": (7, 9), "all": (1, 9)}.items():
            say(f"-- {kd}, lead {lg}")
            for s in SYSTEMS[:-1]:
                g = pairs[(pairs.system == s) & (pairs.kind == kd) & pairs.ai_lead.between(l0, l1)].join(per, on=key, how="inner")
                if len(g) < 20:
                    continue
                win = np.where(g.err < g.err_p, 1.0, np.where(g.err == g.err_p, 0.5, 0.0))
                m, ci = boot_share(win, g.platform_number.values)
                tag = "  *" if (ci[0] > 0.5 or ci[1] < 0.5) else ""
                say(f"   {s:7s} n={len(g):5d}  wins {100 * m:4.1f}% [{100 * ci[0]:4.1f}, {100 * ci[1]:4.1f}]{tag}")
                rows.append(dict(kind=kd, leads=lg, system=s, n=len(g), win_vs_persistence=m, lo=ci[0], hi=ci[1]))
    say("   * = CI excludes 50%")
    pd.DataFrame(rows).to_csv(f"{out}/s7i_win_vs_persistence.csv", index=False)

    say("\n== B. CLOSEST FORECAST: share of profiles where each system is closest (all six present, AI lead 2-7)")
    W = pairs[pairs.ai_lead.between(2, 7)].pivot_table(index=key + ["kind", "platform_number", "ai_lead"], columns="system", values="err")
    W = W.dropna(subset=SYSTEMS)
    rows = []
    for kd in ["anticyclone", "cyclone", "outside"]:
        for lg, (l0, l1) in {"2-4": (2, 4), "5-7": (5, 7), "all": (2, 7)}.items():
            g = W[(W.index.get_level_values("kind") == kd) & (W.index.get_level_values("ai_lead") >= l0) & (W.index.get_level_values("ai_lead") <= l1)]
            best = g[SYSTEMS].values.argmin(1); fl = g.index.get_level_values("platform_number").values
            txt = []
            for j, s in enumerate(SYSTEMS):
                m, ci = boot_share((best == j).astype(float), fl)
                txt.append(f"{s} {100 * m:4.1f}% [{100 * ci[0]:.0f},{100 * ci[1]:.0f}]")
                rows.append(dict(kind=kd, leads=lg, system=s, n=len(g), share_closest=m, lo=ci[0], hi=ci[1]))
            say(f"-- {kd:11s} lead {lg} n={len(g):5d}: " + "  ".join(txt))
    say(f"   no-skill reference: {100 / len(SYSTEMS):.1f}% each")
    pd.DataFrame(rows).to_csv(f"{out}/s7i_closest.csv", index=False)
    open(f"{out}/s7i_win_rate.txt", "w").write("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
