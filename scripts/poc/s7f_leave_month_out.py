"""S7f: research-plan step 8 check, "results stable when one month is left out", for the headline slope differences.
Reads s7_eval_pairs.csv (band_* columns).   python scripts/poc/s7f_leave_month_out.py data/poc2"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles

HEADLINE = [("cyclone", "all", "point", "xihe", "persistence"), ("cyclone", "all", "shifted", "xihe", "persistence"),
            ("anticyclone", "7-9", "point", "wenhai", "persistence"), ("anticyclone", "7-9", "shifted", "wenhai", "persistence"),
            ("cyclone", "all", "point", "glonet", "persistence")]


def main(out):
    pairs = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    meta = load_profiles(out).reset_index(drop=True)
    pairs["month"] = pd.to_datetime(meta.day).dt.month.values[pairs.row.values]
    lines = ["Slope difference (paired) with each calendar month left out: full / min / max over 12 drops", ""]
    for kd, lg, samp, a_, b_ in HEADLINE:
        P = pairs[(pairs.kind == kd) & ((pairs.lead >= 7) if lg != "all" else True)]
        if samp == "shifted":
            P = P[P.matched]
        col = f"band_{samp}"
        mm = P[P.system == a_].merge(P[P.system == b_], on=["platform_number", "lead", "row"], suffixes=("", "_b"))
        mm = mm.dropna(subset=["band_obs", col, col + "_b"])
        d = lambda m: (m.band_obs * m[col]).sum() / (m.band_obs ** 2).sum() - (m.band_obs * m[col + "_b"]).sum() / (m.band_obs ** 2).sum()
        drops = [d(mm[mm.month != k]) for k in range(1, 13)]
        lines.append(f"{kd:11s} lead {lg:3s} {samp:7s} {a_:6s} - {b_:11s} n={len(mm):4d}  full {d(mm):+.3f}  "
                     f"min {min(drops):+.3f}  max {max(drops):+.3f}  sign kept: {all(np.sign(x) == np.sign(d(mm)) for x in drops)}")
    open(f"{out}/s7f_leave_month_out.txt", "w").write("\n".join(lines)); print("\n".join(lines))


if __name__ == "__main__":
    main(sys.argv[1])
