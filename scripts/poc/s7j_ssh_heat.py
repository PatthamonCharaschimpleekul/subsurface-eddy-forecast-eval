"""S7j: does each forecast keep the observed link between sea surface height and subsurface heat inside eddies?
  1. Coupling. At every in-eddy Argo profile: eta' = local SSH anomaly (field minus a Gaussian large-scale part,
     sigma 130 km, half-power wavelength ~700 km like the eddy detector), T' = 100-400 m mean temperature anomaly (the primary band of s7_eval).
     Observed pair: DUACS ADT + Argo. Forecast pair: forecast zos + forecast T at the same place and valid day.
     Per system: regression slope dT'/deta' (C per cm, with intercept: co-variation only) and correlation r, vs the
     observed ones; and the mean-ratio coupling (mean T'f / mean T'o) / (mean eta'f / mean eta'o), 1 = the forecast
     carries the observed heat per cm of its own eddy-mean SSH anomaly.
     Error test: how much of the forecast subsurface error (T'f - T'o) is explained by its surface error
     (eta'f - eta'o)? R^2 of that regression; low R^2 = surface and subsurface errors are decoupled.
  2. Heat content. Q' = rho*cp * integral of T' over 100-400 m (kJ/cm^2), forecast minus Argo: bias, RMSE,
     relative error, by eddy type and lead group.
All CIs: 95% float bootstrap. Local files only.
  python scripts/poc/s7j_ssh_heat.py data/poc2 data/obs/duacs_my_2024q1.nc data/obs/duacs_my_2024rest.nc
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr
from scipy.ndimage import gaussian_filter
from scipy.interpolate import RegularGridInterpolator
sys.path.insert(0, os.path.dirname(__file__))
from common import load_profiles
from s5_extract import unpack, Z_SCALE

SIGMA_KM = 130.0
RHO_CP = 1025 * 3990.0          # J m-3 K-1
LAYER_M = 300.0                  # 100-400 m
SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
rng = np.random.default_rng(0)
NB = 1000


def highpass(z, lat, lon):
    """z minus its Gaussian-smoothed large-scale part; NaN-aware (normalised convolution)."""
    dlat = abs(lat[1] - lat[0]) * 111.0; dlon = abs(lon[1] - lon[0]) * 111.0 * np.cos(np.radians(np.mean(lat)))
    sig = (SIGMA_KM / dlat, SIGMA_KM / dlon)
    ok = np.isfinite(z); w = gaussian_filter(ok.astype(float), sig, mode="nearest")
    big = gaussian_filter(np.where(ok, z, 0.0), sig, mode="nearest") / np.where(w > 0.2, w, np.nan)
    return z - big


def at(field, lat, lon, la, lo):
    f = RegularGridInterpolator((lat, lon), field, bounds_error=False, fill_value=np.nan)
    return f(np.column_stack([la, lo]))


def ols(x, y):
    ok = np.isfinite(x) & np.isfinite(y); x, y = x[ok], y[ok]
    if len(x) < 10:
        return np.nan, np.nan
    c = np.cov(x, y); return c[0, 1] / c[0, 0], c[0, 1] / np.sqrt(c[0, 0] * c[1, 1])


def boot(fn, fl, *cols):
    ids = np.unique(fl); idx = {p: np.flatnonzero(fl == p) for p in ids}
    out = []
    for _ in range(NB):
        k = np.concatenate([idx[p] for p in rng.choice(ids, len(ids))])
        out.append(fn(*[c[k] for c in cols]))
    return np.nanpercentile(np.array(out), [2.5, 97.5], axis=0)


def main(out, *duacs):
    pairs = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    P = np.load(f"{out}/s7_eval_profiles.npz"); D = P["depths"]; Z = (D >= 100) & (D <= 400)
    meta = load_profiles(out).reset_index(drop=True)
    pairs["lat"], pairs["lon"] = meta.latitude.values[pairs.row], meta.longitude.values[pairs.row]
    pairs["day"] = meta.day.values[pairs.row]
    pairs["To"] = np.nanmean(P["Ao"][:, Z], 1); pairs["Tf"] = np.nanmean(P["Ap"][:, Z], 1)
    pairs = pairs[pairs.kind != "outside"].copy()

    # observed eta' from DUACS on the profile day
    adt = xr.concat([xr.open_dataset(f).adt for f in duacs], dim="time")
    adt = adt.sel(time=~adt.indexes["time"].duplicated())
    la_o, lo_o = adt.latitude.values, adt.longitude.values
    eo = {}
    for day, g in meta.iloc[np.unique(pairs.row)].groupby("day"):
        sel = adt.sel(time=adt.time.dt.floor("D") == np.datetime64(day))
        if sel.sizes["time"]:
            hp = highpass(sel.isel(time=0).values, la_o, lo_o)
            eo.update(zip(g.index, 100 * at(hp, la_o, lo_o, g.latitude.values, g.longitude.values)))
    pairs["eta_o"] = pairs.row.map(eo)

    # forecast eta' from its own zos on the valid day (persistence: the frozen nowcast)
    pairs["eta_f"] = np.nan
    for system in SYSTEMS:
        src = "nowcast" if system == "persistence" else system
        for f in sorted(glob.glob(f"{out}/fc/{src}_*.npz")):
            start = pd.Timestamp(os.path.basename(f).split("_")[1][:8])
            sub = pairs[(pairs.system == system) & (pd.to_datetime(pairs.start) == start)]
            if not len(sub):
                continue
            m = np.load(f); times = pd.to_datetime(m["times"]); lat, lon = m["lat"], m["lon"]
            for day, g in sub.groupby("day"):
                k = 0 if src == "nowcast" else np.flatnonzero(times == pd.Timestamp(day))
                if src != "nowcast":
                    if not len(k):
                        continue
                    k = int(k[0])
                hp = highpass(unpack(m["zos"][k], Z_SCALE), lat, lon)
                pairs.loc[g.index, "eta_f"] = 100 * at(hp, lat, lon, g.lat.values, g.lon.values)
        print(system, "eta done", flush=True)

    lines = []
    say = lambda s="": (print(s), lines.append(s))
    say("== 1. SSH-HEAT COUPLING in eddies (all leads; eta' in cm, T' = 100-400 m mean anomaly in C) [95% CI by float]")
    say("   'Argo' row uses DUACS eta' and Argo T' at the same profiles as the system below it.")
    rows = []
    for kd in ["anticyclone", "cyclone", "both"]:
        say(f"-- {kd}")
        for s in SYSTEMS:
            g = pairs[(pairs.system == s) & ((pairs.kind == kd) if kd != "both" else True)].dropna(subset=["eta_o", "eta_f", "To", "Tf"])
            fl = g.platform_number.values
            eo_, ef_, to_, tf_ = (g[c].values for c in ("eta_o", "eta_f", "To", "Tf"))
            bo, ro = ols(eo_, to_); bf, rf = ols(ef_, tf_)
            mr = lambda a, b, c, d: (d.mean() / c.mean()) / (b.mean() / a.mean())
            ci = boot(lambda a, b, c, d: np.r_[ols(a, c)[0], ols(b, d)[0], ols(b, d)[0] - ols(a, c)[0], ols(b - a, d - c)[1] ** 2,
                                               np.polyfit(a, b, 1)[0], mr(a, b, c, d), b.mean() / a.mean(), d.mean() / c.mean()],
                      fl, eo_, ef_, to_, tf_)
            r2 = ols(ef_ - eo_, tf_ - to_)[1] ** 2
            eta_slope = np.polyfit(eo_, ef_, 1)[0]
            say(f"   {s:11s} n={len(g):5d}  Argo dT/deta {bo:.3f} (r {ro:.2f})  forecast {bf:.3f} [{ci[0][1]:.3f},{ci[1][1]:.3f}] "
                f"(r {rf:.2f})  diff {bf - bo:+.3f} [{ci[0][2]:+.3f},{ci[1][2]:+.3f}]   eta'f on eta'o {eta_slope:.2f}   "
                f"R2(subsurface err ~ surface err) {r2:.2f} [{ci[0][3]:.2f},{ci[1][3]:.2f}]   mean ratios eta {ef_.mean() / eo_.mean():.2f} "
                f"T {tf_.mean() / to_.mean():.2f} -> heat per cm {mr(eo_, ef_, to_, tf_):.2f} [{ci[0][5]:.2f},{ci[1][5]:.2f}]")
            rows.append(dict(kind=kd, system=s, n=len(g), b_obs=bo, r_obs=ro, b_fc=bf, b_fc_lo=ci[0][1], b_fc_hi=ci[1][1], r_fc=rf,
                             b_diff=bf - bo, b_diff_lo=ci[0][2], b_diff_hi=ci[1][2], eta_slope=eta_slope, r2_err=r2,
                             r2_lo=ci[0][3], r2_hi=ci[1][3], eta_mean_ratio=ef_.mean() / eo_.mean(), T_mean_ratio=tf_.mean() / to_.mean(),
                             heat_per_cm=mr(eo_, ef_, to_, tf_), heat_per_cm_lo=ci[0][5], heat_per_cm_hi=ci[1][5]))
    C = pd.DataFrame(rows); C.to_csv(f"{out}/s7j_coupling.csv", index=False)

    say("\n== 2. HEAT CONTENT anomaly 100-400 m (kJ/cm2): forecast minus Argo [95% CI by float]")
    k = RHO_CP * LAYER_M / 1e7  # C -> kJ/cm2
    pairs["Qo"], pairs["Qf"] = k * pairs.To, k * pairs.Tf
    pairs["lead_group"] = pd.cut(pairs.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"])
    rows = []
    for kd in ["anticyclone", "cyclone"]:
        for lg in ["1-3", "4-6", "7-9", "all"]:
            say(f"-- {kd}, lead {lg}")
            for s in SYSTEMS:
                g = pairs[(pairs.system == s) & (pairs.kind == kd) & ((pairs.lead_group == lg) if lg != "all" else True)].dropna(subset=["Qo", "Qf"])
                if len(g) < 20:
                    continue
                e = (g.Qf - g.Qo).values; fl = g.platform_number.values
                ci = boot(lambda e_, q_: np.r_[e_.mean(), np.sqrt((e_ ** 2).mean()), e_.mean() / q_.mean()], fl, e, g.Qo.values)
                say(f"   {s:11s} n={len(g):4d}  Argo mean {g.Qo.mean():+6.1f}  bias {e.mean():+6.1f} [{ci[0][0]:+.1f},{ci[1][0]:+.1f}]  "
                    f"RMSE {np.sqrt((e ** 2).mean()):5.1f} [{ci[0][1]:.1f},{ci[1][1]:.1f}]  bias/mean {100 * e.mean() / g.Qo.mean():+5.1f}% "
                    f"[{100 * ci[0][2]:+.1f},{100 * ci[1][2]:+.1f}]")
                rows.append(dict(kind=kd, leads=lg, system=s, n=len(g), Q_obs=g.Qo.mean(), bias=e.mean(), bias_lo=ci[0][0], bias_hi=ci[1][0],
                                 rmse=np.sqrt((e ** 2).mean()), rmse_lo=ci[0][1], rmse_hi=ci[1][1], rel_bias=e.mean() / g.Qo.mean()))
    pd.DataFrame(rows).to_csv(f"{out}/s7j_heat_content.csv", index=False)
    open(f"{out}/s7j_ssh_heat.txt", "w").write("\n".join(lines))
    pairs[["system", "start", "lead", "row", "kind", "platform_number", "eta_o", "eta_f", "To", "Tf"]].to_csv(f"{out}/s7j_pairs.csv", index=False)

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, len(SYSTEMS) + 1, figsize=(17, 3), sharex=True, sharey=True)
    g = pairs[pairs.system == "persistence"].dropna(subset=["eta_o", "To"])
    panels = [("Argo + DUACS", g.eta_o, g.To)] + [(s, pairs[pairs.system == s].eta_f, pairs[pairs.system == s].Tf) for s in SYSTEMS]
    for ax, (name, x, y) in zip(axs, panels):
        ok = np.isfinite(x) & np.isfinite(y)
        ax.scatter(x[ok], y[ok], s=2, alpha=0.3, c="k")
        b, r = ols(x.values, y.values); xx = np.array([-60, 60])
        ax.plot(xx, b * xx + (y[ok].mean() - b * x[ok].mean()), "r", lw=1.2)
        ax.set_title(f"{name}\nslope {b:.3f} C/cm, r {r:.2f}", fontsize=8.5); ax.set_xlabel("eta' (cm)")
        ax.axhline(0, color="0.7", lw=0.6); ax.axvline(0, color="0.7", lw=0.6)
    axs[0].set_ylabel("100-400 m T' (C)"); axs[0].set_xlim(-60, 60); axs[0].set_ylim(-6, 6)
    fig.tight_layout(); fig.savefig(f"{out}/s7j_ssh_heat.png", dpi=150)


if __name__ == "__main__":
    main(*sys.argv[1:])
