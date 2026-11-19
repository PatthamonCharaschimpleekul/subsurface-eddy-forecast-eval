"""S8: manuscript figures that are not already written by s7_*.
  fig1_map.png          study region: 2024 mean DUACS ADT contours and Argo profiles by eddy class
  fig3_strength.png     subsurface strength (band slope, 95% CI) by lead group, system, eddy type, sampling
  fig5_win_rate.png     win rate vs persistence by lead group
Other figures are copied from s7 outputs by the manuscript builder.
  python scripts/poc/s8_figures.py data/poc2 docs/manuscript data/obs/duacs_my_2024q1.nc data/obs/duacs_my_2024rest.nc
"""
import os, sys
import numpy as np, pandas as pd, xarray as xr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(__file__))
from common import BOX, load_profiles

SYS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
LAB = {"glo12": "GLO12", "wenhai": "WenHai", "xihe": "XiHe", "glonet": "GLONET", "langya": "LangYa", "persistence": "Persistence"}
COL = {"glo12": "#1f77b4", "wenhai": "#ff7f0e", "xihe": "#2ca02c", "glonet": "#d62728", "langya": "#9467bd", "persistence": "#555555"}
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5})


def fig_map(out, dst, duacs):
    adt = xr.concat([xr.open_dataset(f).adt for f in duacs], dim="time").mean("time")
    meta = load_profiles(out).merge(pd.read_csv(f"{out}/obs_eddy_class.csv"), on=["platform_number", "cycle_number"], how="left")
    strong = (meta.radius_pet >= 50) & (meta.amp_pet >= 0.05)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    cs = ax.contour(adt.longitude, adt.latitude, adt, levels=np.arange(0, 2.0, 0.1), colors="0.6", linewidths=0.6)
    ax.clabel(cs, cs.levels[::3], fmt="%.1f", fontsize=6)
    out_ = ~strong | ~meta.kind_pet.isin(["anticyclone", "cyclone"])
    ax.scatter(meta.longitude[out_], meta.latitude[out_], s=2, c="0.75", label=f"outside eddies (n={out_.sum()})")
    for k, c in (("anticyclone", "#c0392b"), ("cyclone", "#2471a3")):
        s = strong & (meta.kind_pet == k)
        ax.scatter(meta.longitude[s], meta.latitude[s], s=4, c=c, label=f"inside {k}s (n={s.sum()})")
    ax.set_xlim(BOX["lon0"], BOX["lon1"]); ax.set_ylim(BOX["lat0"], BOX["lat1"])
    ax.set_xlabel("longitude (°E)"); ax.set_ylabel("latitude (°N)"); ax.set_aspect(1 / np.cos(np.radians(35)))
    ax.legend(loc="lower right", fontsize=7, markerscale=3, framealpha=0.9)
    fig.tight_layout(); fig.savefig(f"{dst}/fig1_map.png", dpi=200)


def fig_strength(out, dst):
    S = pd.read_csv(f"{out}/s7_eval_summary.csv")
    S = S[S.leads != "all"]
    fig, axs = plt.subplots(2, 2, figsize=(7, 5.2), sharey=True, sharex=True)
    for i, kd in enumerate(["anticyclone", "cyclone"]):
        for j, samp in enumerate(["point", "shifted"]):
            ax = axs[i, j]
            for k, s in enumerate(SYS):
                g = S[(S.kind == kd) & (S.sampling == samp) & (S.system == s)].set_index("leads").reindex(["1-3", "4-6", "7-9"])
                x = np.arange(3) + (k - 2.5) * 0.09
                ax.errorbar(x, g.slope, yerr=[g.slope - g.slope_lo, g.slope_hi - g.slope], fmt="o-", ms=3.5, lw=1,
                            capsize=2, color=COL[s], label=LAB[s])
            ax.axhline(1, color="0.7", lw=0.8)
            ax.set_title(f"{kd}s, {'point' if samp == 'point' else 'displacement-corrected'} sampling")
            ax.set_xticks(range(3)); ax.set_xticklabels(["1-3", "4-6", "7-9"])
    for ax in axs[1]: ax.set_xlabel("lead (days)")
    for ax in axs[:, 0]: ax.set_ylabel("strength (regression slope)")
    axs[0, 1].legend(fontsize=7, ncol=2, loc="lower left")
    fig.tight_layout(); fig.savefig(f"{dst}/fig3_strength.png", dpi=200)


def fig_win(out, dst):
    W = pd.read_csv(f"{out}/s7i_win_vs_persistence.csv"); W = W[W.leads != "all"]
    fig, axs = plt.subplots(1, 3, figsize=(7.5, 2.8), sharey=True)
    for ax, kd in zip(axs, ["anticyclone", "cyclone", "outside"]):
        for k, s in enumerate(SYS[:-1]):
            g = W[(W.kind == kd) & (W.system == s)].set_index("leads").reindex(["1-3", "4-6", "7-9"])
            x = np.arange(3) + (k - 2) * 0.09
            ax.errorbar(x, 100 * g.win_vs_persistence, yerr=[100 * (g.win_vs_persistence - g.lo), 100 * (g.hi - g.win_vs_persistence)],
                        fmt="o-", ms=3.5, lw=1, capsize=2, color=COL[s], label=LAB[s])
        ax.axhline(50, color="0.5", lw=0.8, ls="--")
        ax.set_title({"anticyclone": "inside anticyclones", "cyclone": "inside cyclones", "outside": "outside eddies"}[kd])
        ax.set_xticks(range(3)); ax.set_xticklabels(["1-3", "4-6", "7-9"]); ax.set_xlabel("lead (days)")
    axs[0].set_ylabel("win rate vs persistence (%)"); axs[0].legend(fontsize=6.5, loc="lower right")
    fig.tight_layout(); fig.savefig(f"{dst}/fig5_win_rate.png", dpi=200)


if __name__ == "__main__":
    out, dst, *duacs = sys.argv[1:]
    os.makedirs(dst, exist_ok=True)
    fig_map(out, dst, duacs); fig_strength(out, dst); fig_win(out, dst)


def fig_coupling(out, dst):
    """fig7: SSH-heat coupling slope (forecast vs Argo) and share of subsurface error explained by surface error."""
    C = pd.read_csv(f"{out}/s7j_coupling.csv")
    fig, axs = plt.subplots(1, 2, figsize=(7.5, 3))
    for j, kd in enumerate(["anticyclone", "cyclone"]):
        g = C[C.kind == kd].set_index("system").reindex(SYS); x = np.arange(len(SYS)) + (j - 0.5) * 0.3
        c = "#c0392b" if kd == "anticyclone" else "#2471a3"
        axs[0].errorbar(x, g.b_fc, yerr=[g.b_fc - g.b_fc_lo, g.b_fc_hi - g.b_fc], fmt="o", ms=4, capsize=2, color=c, label=f"{kd}s")
        axs[0].hlines(g.b_obs, x - 0.13, x + 0.13, color=c, lw=2, alpha=0.5)
        axs[1].errorbar(x, g.r2_err, yerr=[g.r2_err - g.r2_lo, g.r2_hi - g.r2_err], fmt="o", ms=4, capsize=2, color=c, label=f"{kd}s")
    for ax in axs:
        ax.set_xticks(range(len(SYS))); ax.set_xticklabels([LAB[s] for s in SYS], rotation=30, fontsize=8)
    axs[0].set_ylabel("dT'/d$\eta$' (°C per cm)"); axs[0].set_title("(a) heat per cm of SSH (bars: Argo + DUACS)")
    axs[1].set_ylabel("R$^2$"); axs[1].set_title("(b) subsurface error explained by surface error")
    axs[1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(f"{dst}/fig7_coupling.png", dpi=200)


if __name__ == "__main__" and len(sys.argv) > 2:
    fig_coupling(sys.argv[1], sys.argv[2])


def fig_steric(out, dst):
    """fig8: steric consistency in two regions (rows): share of eddy-scale SSH variance not explained by the forecast's
    own steric height, and amplitude ratio SD(h')/SD(SSH'), day 1 (open) vs day 7 (filled)."""
    sy = [s for s in SYS if s != "persistence"]
    fig, axs = plt.subplots(2, 2, figsize=(7.5, 5.4), sharex=True)
    for row, (tag, reg) in enumerate([("", "Kuroshio Extension"), ("_gs", "Gulf Stream")]):
        R = pd.read_csv(f"{out}/s7n_steric_fields{tag}.csv"); R = R[R["sub"] == "all"].copy(); R["amp"] = R.slope / R.r
        for j, (k, lab) in enumerate([(0, "day 1"), (1, "day 7 (LangYa day 6)")]):
            for i, s in enumerate(sy):
                v = R[(R.system == s) & (R.k == k)].groupby("start")
                for ax, c, scale in ((axs[row, 0], "unexplained", 100), (axs[row, 1], "amp", 1)):
                    a = v[c].mean() * scale
                    bs = [a.sample(len(a), replace=True, random_state=n).mean() for n in range(500)]
                    ax.errorbar(i + (j - 0.5) * 0.3, a.mean(), yerr=[[a.mean() - np.percentile(bs, 2.5)], [np.percentile(bs, 97.5) - a.mean()]],
                                fmt="o" if k == 0 else "s", color=COL[s], mfc="white" if k == 0 else COL[s], ms=5, capsize=2,
                                label=lab if (i == 0 and row == 0) else None)
        p0, p1 = ("a", "b") if row == 0 else ("c", "d")
        axs[row, 0].set_ylabel("%"); axs[row, 0].set_title(f"({p0}) {reg}: SSH variance not explained", fontsize=9)
        axs[row, 1].set_ylabel("SD(steric) / SD(SSH)"); axs[row, 1].set_title(f"({p1}) {reg}: amplitude ratio", fontsize=9)
    for ax in axs[1]:
        ax.set_xticks(range(len(sy))); ax.set_xticklabels([LAB[s] for s in sy], fontsize=8)
    axs[0, 0].legend(fontsize=7, loc="upper left")
    fig.tight_layout(); fig.savefig(f"{dst}/fig8_steric.png", dpi=200)


if __name__ == "__main__" and len(sys.argv) > 2:
    fig_steric(sys.argv[1], sys.argv[2])
