"""Merge two S2 outputs (argo_profiles.npz) into one, dropping duplicate (platform, cycle) profiles.

  python scripts/poc/merge_argo.py data/poc2/argo_profiles.npz data/poc2/argo_rest/argo_profiles.npz
  (the first file is replaced; a backup is kept as *_before_merge.npz)
"""
import shutil, sys
import numpy as np, pandas as pd


def main(base, extra):
    a, b = np.load(base, allow_pickle=True), np.load(extra, allow_pickle=True)
    assert np.array_equal(a["depths"], b["depths"])
    meta = pd.concat([pd.DataFrame.from_records(a["meta"]), pd.DataFrame.from_records(b["meta"])], ignore_index=True)
    T, S = np.concatenate([a["T"], b["T"]]), np.concatenate([a["S"], b["S"]])
    keep = ~meta.duplicated(["platform_number", "cycle_number"]).values
    na, nb = len(a["T"]), len(b["T"])  # read before the base file is replaced
    shutil.copy(base, base.replace(".npz", "_before_merge.npz"))
    np.savez_compressed(base, meta=meta[keep].reset_index(drop=True).to_records(index=False), T=T[keep], S=S[keep], depths=a["depths"])
    print(f"merged: {na} + {nb} -> {int(keep.sum())} profiles")


if __name__ == "__main__":
    main(*sys.argv[1:3])
