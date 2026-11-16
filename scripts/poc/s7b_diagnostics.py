"""S7b: where does the weak eddy core come from?  Uses POC files only (no download).
  Test 1-2  strength ratio by lead day 0..9 (lead 0 = GLO12 initial state vs same-day Argo)
  Test 3    same, keeping only pairs whose forecast eddy centre lies close to the observed one (S6)
  Test 4    block bootstrap (by float) of the median anticyclone ratio at lead 7-9 per system
            and of the differences between systems

  python scripts/poc/s7b_diagnostics.py data/poc data/pilot/argo_2024_eddy_class_pet.csv
"""
import glob, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from s7_metrics import prepare, measures

rng = np.random.default_rng(0)


def pairs_table(out, Aobs, C, key_row, kind):
    rows = []
    for f in sorted(glob.glob(f"{out}/fc/*_2024*.npz")):
        system = os.path.basename(f).split("_")[0]
        m = np.load(f)
        for (p, c), lead, Tf in zip(m["keys"], m["lead"], m["T"]):
            k = (int(p), int(c))
            if k not in key_row or kind.get(k, "outside") == "outside":
                continue
            i = key_row[k]
            r, ce, e = measures(Aobs[i], Tf - C[i])
            rows.append(dict(system=system, lead=int(lead), platform_number=k[0], cycle_number=k[1], kind=kind[k],
                             ratio=r, rmse=e))
    return pd.DataFrame(rows)


def boot_median(df, col="ratio", n=2000):
    """Median and 95% interval, resampling whole floats."""
    floats = df.platform_number.unique()
    groups = {f: df.loc[df.platform_number == f, col].dropna().values for f in floats}
    meds = []
    for _ in range(n):
        pick = rng.choice(floats, len(floats), replace=True)
        v = np.concatenate([groups[f] for f in pick])
        if len(v):
            meds.append(np.median(v))
    return np.median(df[col].dropna()), np.percentile(meds, 2.5), np.percentile(meds, 97.5)


def boot_diff(a, b, n=2000):
    """Median ratio difference a - b on the same pairs, resampling whole floats."""
    m = a.merge(b, on=["platform_number", "cycle_number", "lead"], suffixes=("_a", "_b")).dropna(subset=["ratio_a", "ratio_b"])
    floats = m.platform_number.unique()
    d = []
    for _ in range(n):
        s = pd.concat([m[m.platform_number == f] for f in rng.choice(floats, len(floats), replace=True)])
        d.append(np.median(s.ratio_a) - np.median(s.ratio_b))
    return np.median(m.ratio_a) - np.median(m.ratio_b), np.percentile(d, 2.5), np.percentile(d, 97.5), len(m), len(floats)


def main(out, obs_class):
    meta, Tobs, C, Aobs, key_row, kind = prepare(out, obs_class, verbose=False)
    df = pairs_table(out, Aobs, C, key_row, kind)
    pers = df[df.system == "persistence"]

    print("TEST 1-2  median strength ratio by lead day (in-eddy pairs)")
    t = df[df.system != "persistence"].pivot_table(index="lead", columns=["kind", "system"], values="ratio", aggfunc="median")
    n = df[df.system != "persistence"].pivot_table(index="lead", columns=["kind", "system"], values="ratio", aggfunc="count")
    with pd.option_context("display.width", 200):
        print(t.round(2).to_string()); print("pairs per cell (min/max):", int(n.min().min()), int(n.max().max()))
    print("persistence, by lead:", pers.groupby("lead").ratio.median().round(2).to_dict())

    m = pd.read_csv(f"{out}/s6_matches.csv")
    close = m[m.matched & (m.pos_err_km <= 25)][["system", "lead", "platform_number", "cycle_number"]]
    dc = df.merge(close, on=["system", "lead", "platform_number", "cycle_number"])
    dc["lead_group"] = pd.cut(dc.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"])
    df["lead_group"] = pd.cut(df.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"])
    print("\nTEST 3  median ratio, all in-eddy pairs vs pairs with forecast eddy centre within 25 km")
    a = df[df.system.isin(["glo12", "wenhai", "xihe", "glonet"])].groupby(["kind", "system", "lead_group"], observed=True).ratio.agg(["median", "count"])
    b = dc.groupby(["kind", "system", "lead_group"], observed=True).ratio.agg(["median", "count"])
    print(a.join(b, rsuffix="_close").round(2).to_string())

    print("\nTEST 4  anticyclones, lead 7-9: median ratio [95% interval, bootstrap by float]")
    sel = lambda s: df[(df.system == s) & (df.kind == "anticyclone") & (df.lead >= 7)]
    for s in ["glo12", "wenhai", "xihe", "glonet", "persistence"]:
        med, lo, hi = boot_median(sel(s)); print(f"  {s:11s} {med:.2f} [{lo:.2f}, {hi:.2f}]  pairs={sel(s).ratio.count()}  floats={sel(s).platform_number.nunique()}")
    for a_, b_ in [("wenhai", "xihe"), ("wenhai", "glonet"), ("glo12", "xihe"), ("glo12", "glonet")]:
        d, lo, hi, n_, nf = boot_diff(sel(a_), sel(b_))
        print(f"  {a_} - {b_}: {d:+.2f} [{lo:+.2f}, {hi:+.2f}]  (pairs={n_}, floats={nf})")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
