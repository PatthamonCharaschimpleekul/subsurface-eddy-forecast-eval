"""S7d: could the weak-core result come from how we measure it?
  1. Synthetic test: a forecast equal to Argo plus realistic noise must score a ratio of ~1.
  2. Same data, other ratio definitions that have no selection on the observed maximum:
       band     composite of mean anomaly over 100-400 m: mean(forecast) / mean(Argo) over all in-eddy pairs
       slope    regression slope of forecast band anomaly on Argo band anomaly (through the origin)
  3. Other anomaly references: WOA23 only; WOA23 + background from Argo (current);
     WOA23 + background from the forecast itself (each side uses its own surroundings).

  python scripts/poc/s7d_metric_checks.py data/poc data/pilot/argo_2024_eddy_class_pet.csv
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS
from s7_metrics import prepare, measures, background, climatology_at

BAND = (DEPTHS >= 100) & (DEPTHS <= 400)
rng = np.random.default_rng(1)


def per_pair_median(Ao, Af):
    return np.nanmedian([measures(a, f)[0] for a, f in zip(Ao, Af)])


def band(A):
    return np.nanmean(A[:, BAND], axis=1)


def band_ratio(Ao, Af):
    bo, bf = band(Ao), band(Af); ok = np.isfinite(bo) & np.isfinite(bf)
    return np.mean(bf[ok]) / np.mean(bo[ok])


def slope(Ao, Af):
    bo, bf = band(Ao), band(Af); ok = np.isfinite(bo) & np.isfinite(bf)
    return np.sum(bo[ok] * bf[ok]) / np.sum(bo[ok] ** 2)


def load_pairs(out, key_row):
    P = []
    for f in sorted(glob.glob(f"{out}/fc/*_2024*.npz")):
        system = os.path.basename(f).split("_")[0]
        m = np.load(f)
        for (p, c), lead, Tf in zip(m["keys"], m["lead"], m["T"]):
            if (int(p), int(c)) in key_row:
                P.append((system, int(lead), key_row[(int(p), int(c))], Tf))
    return P


def main(out, obs_class):
    meta, Tobs, C, Aobs, key_row, kind = prepare(out, obs_class, verbose=False)
    kinds = np.array([kind.get(k, "outside") for k in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc"))
    eddy_rows = np.flatnonzero(kinds != "outside")

    print("1. SYNTHETIC perfect forecast + noise (vertically correlated, 100 m scale)")
    for sd in (0.0, 0.3, 0.5, 0.8):
        noise = rng.normal(0, sd, (len(eddy_rows), len(DEPTHS)))
        k = np.exp(-np.abs(np.subtract.outer(DEPTHS, DEPTHS)) / 100.0)
        noise = noise @ np.linalg.cholesky(k + 1e-9 * np.eye(len(DEPTHS))).T
        Ao = Aobs[eddy_rows]; Af = Ao + noise
        print(f"   noise sd {sd:.1f} C: current measure {per_pair_median(Ao, Af):.2f} | band {band_ratio(Ao, Af):.2f} | slope {slope(Ao, Af):.2f}")

    P = load_pairs(out, key_row)
    # forecast's own background: per profile, mean forecast raw anomaly over leads, per system
    rawF = {}
    for system in {p[0] for p in P}:
        acc = {}
        for s, lead, i, Tf in P:
            if s == system:
                acc.setdefault(i, []).append(Tf - clim[i])
        arr = np.full_like(Aobs, np.nan)
        for i, v in acc.items():
            arr[i] = np.nanmean(v, axis=0)
        rawF[system] = background(meta, arr, kinds)

    print("\n2-3. RATIO BY DEFINITION AND REFERENCE (in-eddy pairs)")
    rows = []
    groups = [("glo12", [0]), ("glo12", range(1, 10)), ("wenhai", range(1, 10)), ("xihe", range(1, 10)),
              ("glonet", range(1, 10)), ("persistence", range(1, 10)),
              ("glo12", range(7, 10)), ("wenhai", range(7, 10)), ("xihe", range(7, 10)), ("glonet", range(7, 10))]
    for system, leads in groups:
        for kd in ["anticyclone", "cyclone"]:
            sel = [(i, Tf) for s, l, i, Tf in P if s == system and l in leads and kinds[i] == kd]
            if len(sel) < 10:
                continue
            I = np.array([i for i, _ in sel]); TF = np.array([t for _, t in sel])
            bg_obs = C - clim
            refs = {"WOA only": (Tobs[I] - clim[I], TF - clim[I]),
                    "WOA + Argo bg": (Aobs[I], TF - C[I])}
            bgf = rawF.get(system if system != "persistence" else "glo12")
            if bgf is not None:
                refs["WOA + own bg"] = (Aobs[I], TF - clim[I] - bgf[I])
            for ref, (Ao, Af) in refs.items():
                rows.append(dict(system=system, leads=f"{min(leads)}-{max(leads)}", kind=kd, ref=ref, n=len(I),
                                 current=per_pair_median(Ao, Af), band=band_ratio(Ao, Af), slope=slope(Ao, Af)))
    df = pd.DataFrame(rows)
    with pd.option_context("display.width", 200, "display.max_rows", 200):
        print(df.round(2).to_string(index=False))
    df.to_csv(f"{out}/s7d_metric_checks.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
