"""S7: per forecast-profile pair, anomaly profiles against WOA23 and three measures:
  ratio      forecast anomaly / observed anomaly at the observed core depth (where |obs anomaly| is largest;
             only when that anomaly is at least MIN_CORE degC)
  core_err   depth of the forecast's largest same-sign anomaly minus the observed core depth (m)
  rmse       temperature RMSE over 10-500 m
Baselines: persistence (GLO12 lead 0 held fixed) and climatology (zero anomaly).
Writes data/poc/s7_pairs.csv, data/poc/s7_summary.csv, data/poc/s7_composites.png and prints the pass checks.

  python scripts/poc/s7_metrics.py data/poc data/pilot/argo_2024_eddy_class_pet.csv
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS
from s5_extract import load_profiles

MIN_CORE = 0.5  # degC


def climatology_at(meta, woa):
    out = np.full((len(meta), len(DEPTHS)), np.nan)
    for mth, g in meta.groupby(meta.day.dt.month):
        c = woa.theta.sel(month=mth).interp(lat=xr.DataArray(g.latitude.values, dims="p"),
                                             lon=xr.DataArray(g.longitude.values, dims="p")).interp(depth=DEPTHS)
        out[meta.index.get_indexer(g.index)] = c.transpose("p", "depth").values
    return out


def background(meta, Aobs, kinds, radius_deg=5.0, days=15):
    """Large-scale background anomaly at each profile: median observed anomaly of outside-eddy profiles within
    radius_deg and +-days. Removes year-specific large-scale warmth that WOA23 (1991-2020) does not contain, so the
    eddy anomaly is measured against its surroundings. Applied identically to observations and forecasts."""
    out = np.full_like(Aobs, np.nan)
    o = np.flatnonzero(kinds == "outside")
    lat, lon, t = meta.latitude.values, meta.longitude.values, meta.day.values
    for i in range(len(meta)):
        near = o[(np.abs(lat[o] - lat[i]) <= radius_deg) & (np.abs(lon[o] - lon[i]) <= radius_deg)
                 & (np.abs((t[o] - t[i]).astype("timedelta64[D]").astype(int)) <= days) & (o != i)]
        if len(near) >= 5:
            out[i] = np.nanmedian(Aobs[near], axis=0)
    return out


def measures(Ao, Af):
    ok = np.isfinite(Ao) & np.isfinite(Af)
    if ok.sum() < 10:
        return np.nan, np.nan, np.nan
    rmse = float(np.sqrt(np.mean((Af[ok] - Ao[ok]) ** 2)))
    i = np.flatnonzero(ok)[np.argmax(np.abs(Ao[ok]))]
    if abs(Ao[i]) < MIN_CORE:
        return np.nan, np.nan, rmse
    sign = np.sign(Ao[i])
    j = np.flatnonzero(ok)[np.argmax(sign * Af[ok])]
    return float(Af[i] / Ao[i]), float(DEPTHS[j] - DEPTHS[i]), rmse


def prepare(out, obs_class, verbose=True):
    """Observed profiles, reference C (= WOA23 + local background), anomalies, key->row map, eddy kind per key."""
    meta = load_profiles(out).reset_index(drop=True)
    Tobs = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)["T"]
    key_row = {(int(p), int(c)): i for i, (p, c) in enumerate(zip(meta.platform_number, meta.cycle_number))}
    cls = pd.read_csv(obs_class).set_index(["platform_number", "cycle_number"])
    strong = (cls.radius_pet >= 50) & (cls.amp_pet >= 0.05) & cls.kind_pet.isin(["anticyclone", "cyclone"])
    kind = {k: (cls.kind_pet[k] if strong[k] else "outside") for k in cls.index}
    kinds = np.array([kind.get(k, "outside") for k in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc"))
    raw = Tobs - clim
    bg = background(meta, raw, kinds)
    if verbose:
        for k in ["anticyclone", "cyclone", "outside"]:
            print(f"  anomaly vs WOA23 only, {k:11s}: 100/300 m", np.round(np.nanmean(raw[kinds == k], 0)[[9, 29]], 2))
        print(f"  profiles with a local background: {np.isfinite(bg[:, 9]).mean() * 100:.0f}%")
    C = clim + bg  # reference = climatology + local large-scale anomaly
    return meta, Tobs, C, Tobs - C, key_row, kind


def main(out, obs_class):
    meta, Tobs, C, Aobs, key_row, kind = prepare(out, obs_class)
    kinds = np.array([kind.get(k, "outside") for k in zip(meta.platform_number, meta.cycle_number)])

    rows = []
    for f in sorted(glob.glob(f"{out}/fc/*_2024*.npz")):
        system, start = os.path.basename(f)[:-4].split("_")
        m = np.load(f)
        for (p, c), lead, Tf in zip(m["keys"], m["lead"], m["T"]):
            if lead < 1 or (int(p), int(c)) not in key_row:
                continue
            i = key_row[(int(p), int(c))]
            r, ce, e = measures(Aobs[i], Tf - C[i])
            rows.append(dict(system=system, start=start, lead=int(lead), platform_number=int(p), cycle_number=int(c),
                             kind=kind.get((int(p), int(c)), "outside"), ratio=r, core_err=ce, rmse=e))
    df = pd.DataFrame(rows)
    # climatology baseline: zero anomaly, scored on the same pairs as GLO12
    clim = df[df.system == "glo12"].copy(); clim["system"] = "climatology"
    for idx, row in clim.iterrows():
        i = key_row[(row.platform_number, row.cycle_number)]
        r, ce, e = measures(Aobs[i], np.zeros(len(DEPTHS)))
        clim.loc[idx, ["ratio", "core_err", "rmse"]] = [r, ce, e]
    df = pd.concat([df, clim], ignore_index=True)
    df["lead_group"] = pd.cut(df.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"])
    df.to_csv(f"{out}/s7_pairs.csv", index=False)

    summ = (df.groupby(["kind", "system", "lead_group"], observed=True)
              .agg(n=("rmse", "size"), rmse=("rmse", "mean"), ratio_median=("ratio", "median"),
                   n_ratio=("ratio", "count"), core_abs_err=("core_err", lambda x: np.nanmean(np.abs(x))))
              .reset_index())
    summ.to_csv(f"{out}/s7_summary.csv", index=False)
    with pd.option_context("display.width", 160, "display.max_rows", 200):
        print(summ.round(2).to_string(index=False))

    # pass checks
    print("\nPASS CHECKS")
    for k in ["anticyclone", "cyclone", "outside"]:
        a = np.nanmean(Aobs[kinds == k], axis=0)
        print(f"  observed {k:11s} n={int((kinds == k).sum()):4d}  mean anomaly at 100/200/300/400 m:",
              np.round(a[[9, 19, 29, 39]], 2), " max |anom| depth:", int(DEPTHS[np.nanargmax(np.abs(a))]), "m")
    per = df[df.system == "persistence"].groupby("lead").rmse.mean().round(3).to_dict()
    cl = df[df.system == "climatology"].groupby("lead").rmse.mean().round(3).to_dict()
    print("  persistence RMSE by lead:", per)
    print("  climatology RMSE by lead:", cl)
    print("  GLO12 RMSE, all pairs 10-500 m:", round(df[df.system == "glo12"].rmse.mean(), 3))

    # composites figure
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(9, 5), sharey=True)
    for ax, k in zip(axs, ["anticyclone", "cyclone"]):
        rows_k = [key_row[(p, c)] for (p, c) in zip(df.platform_number, df.cycle_number) if kind.get((p, c)) == k]
        ax.plot(np.nanmean(Aobs[np.unique(rows_k)], 0), DEPTHS, "k", lw=2.5, label="Argo")
        for s in ["glo12", "wenhai", "xihe", "glonet", "persistence"]:
            sub = df[(df.system == s) & (df.kind == k)]
            if len(sub) == 0:
                continue
            Af = []
            for f in glob.glob(f"{out}/fc/{s}_2024*.npz"):
                m = np.load(f)
                for (p, c), lead, Tf in zip(m["keys"], m["lead"], m["T"]):
                    if lead >= 1 and kind.get((int(p), int(c))) == k and (int(p), int(c)) in key_row:
                        Af.append(Tf - C[key_row[(int(p), int(c))]])
            ax.plot(np.nanmean(Af, 0), DEPTHS, label=s)
        ax.axvline(0, color="0.7", lw=0.8); ax.set_title(f"{k} (POC, Jan-Mar 2024)"); ax.set_xlabel("theta anomaly vs WOA23 + local background (C)")
    axs[0].invert_yaxis(); axs[0].set_ylabel("depth (m)"); axs[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{out}/s7_composites.png", dpi=130)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
