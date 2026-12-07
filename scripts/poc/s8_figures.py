"""S8: manuscript figures (all except fig6, which s7h_example_section.py writes).
  fig1_map.png                 study region: 2024 mean DUACS ADT contours and Argo profiles by eddy class
  fig2_composites.png          composite anomaly profiles, Argo and each forecast
  fig3_strength.png            heatmap: strength at the surface and below it, by system and lead group
  fig4_surface_subsurface.png  surface amplitude ratio vs subsurface strength, one point per system
  fig5_win_rate.png            heatmap: win rate vs persistence by system and lead group
  fig7_coupling.png            SSH-heat coupling and R2 of subsurface on surface error
  fig8_steric.png              steric consistency, day 1 -> day 7, two regions
Colours: validated colour-blind-safe categorical slots (dataviz reference palette, adjacent CVD dE >= 9.1) for the
five forecast systems, grey for persistence (the reference), black for Argo; diverging blue-grey-red for differences.
Every series also carries a text label (axis tick, direct label or cell value), so colour is never the only cue.
  python scripts/poc/s8_figures.py data/poc2 docs/manuscript data/obs/duacs_my_2024q1.nc data/obs/duacs_my_2024rest.nc
  python scripts/poc/s8_figures.py data/poc2 docs/manuscript            (all but fig1)
"""
import os, sys
import numpy as np, pandas as pd, xarray as xr
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
sys.path.insert(0, os.path.dirname(__file__))
from common import BOX, load_profiles

SYS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
FC = SYS[:-1]
LAB = {"glo12": "GLO12", "wenhai": "WenHai", "xihe": "XiHe", "glonet": "GLONET", "langya": "LangYa", "persistence": "Persistence"}
COL = {"glo12": "#2a78d6", "wenhai": "#eb6834", "xihe": "#1baf7a", "glonet": "#eda100", "langya": "#e87ba4", "persistence": "#7a7a78"}
WARM, COLD, MID, INK, MUTED = "#e34948", "#2a78d6", "#f0efec", "#1f1f1e", "#6b6b69"
DIV = LinearSegmentedColormap.from_list("div", [WARM, MID, COLD])  # negative = red (worse), positive = blue (better)
LEADS = ["1-3", "4-6", "7-9", "all"]
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "axes.edgecolor": "0.55", "axes.labelcolor": INK,
                     "xtick.color": "0.35", "ytick.color": "0.35", "axes.spines.top": False, "axes.spines.right": False})
rng = np.random.default_rng(0)


def fig_map(out, dst, duacs):
    adt = xr.concat([xr.open_dataset(f).adt for f in duacs], dim="time").mean("time")
    meta = load_profiles(out).merge(pd.read_csv(f"{out}/obs_eddy_class.csv"), on=["platform_number", "cycle_number"], how="left")
    strong = (meta.radius_pet >= 50) & (meta.amp_pet >= 0.05)
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    land = adt.isnull().astype(float)
    ax.contourf(adt.longitude, adt.latitude, land, levels=[0.5, 1.5], colors=["0.85"], zorder=0)
    ax.contour(adt.longitude, adt.latitude, land, levels=[0.5], colors="0.45", linewidths=0.5)
    cs = ax.contour(adt.longitude, adt.latitude, adt, levels=np.arange(0, 2.0, 0.1), colors="0.6", linewidths=0.6)
    ax.clabel(cs, cs.levels[::3], fmt="%.1f", fontsize=6)
    out_ = ~strong | ~meta.kind_pet.isin(["anticyclone", "cyclone"])
    ax.scatter(meta.longitude[out_], meta.latitude[out_], s=2, c="0.78", label=f"outside eddies (n={out_.sum()})")
    for k, c in (("anticyclone", WARM), ("cyclone", COLD)):
        s = strong & (meta.kind_pet == k)
        ax.scatter(meta.longitude[s], meta.latitude[s], s=4, c=c, label=f"inside {k}s (n={s.sum()})")
    ax.set_xlim(BOX["lon0"], BOX["lon1"]); ax.set_ylim(BOX["lat0"], BOX["lat1"])
    ax.set_xlabel("longitude (°E)"); ax.set_ylabel("latitude (°N)"); ax.set_aspect(1 / np.cos(np.radians(35)))
    ax.legend(loc="lower right", fontsize=7, markerscale=3, framealpha=0.9)
    fig.tight_layout(); fig.savefig(f"{dst}/fig1_map.png", dpi=200); plt.close(fig)


SIG0 = r"$\sigma_0$"   # potential density anomaly (TEOS-10 sigma0), same name as in the text


def fig_composites(out, dst):
    """fig2 (manuscript Figure 3): full-year composite anomaly profiles of temperature, salinity and potential density
    (sigma-0) from 10 to 500 m, Argo and every forecast on the same in-eddy profiles (s7s, all 52 runs, point sampling),
    in the layout of Sun et al. (2017, their Figure 5)."""
    P = pd.read_csv(f"{out}/s7s_pairs.csv"); m = np.load(f"{out}/s7s_profiles.npz"); z = m["depths"]
    cols = [("T", "temperature anomaly (°C)"), ("S", "salinity anomaly (psu)"), ("D", "potential density anomaly (kg/m³)")]
    fig, axs = plt.subplots(2, 3, figsize=(7.6, 7.2), sharey=True)
    for row, kd in enumerate(["anticyclone", "cyclone"]):
        base = (P.kind == kd).values
        for c, (v, xl) in enumerate(cols):
            ax = axs[row, c]
            ax.axvline(0, color="0.8", lw=0.8)
            ax.axhspan(0, 100, color="#e8f3fc", zorder=0); ax.axhspan(100, 400, color="0.94", zorder=0)
            g = base & (P.system == "glo12").values; o = m[v + "o"][g]; ok = np.isfinite(o)
            ids, inv = np.unique(P.platform_number.values[g], return_inverse=True)
            S_, N_ = np.zeros((len(ids), len(z))), np.zeros((len(ids), len(z)))
            np.add.at(S_, inv, np.where(ok, o, 0)); np.add.at(N_, inv, ok)
            W = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=500)
            lo, hi = np.nanpercentile((W @ S_) / (W @ N_), [2.5, 97.5], axis=0)
            ax.plot(lo, z, color="0.35", lw=0.7, ls=":", zorder=4, label="Argo 95% CI"); ax.plot(hi, z, color="0.35", lw=0.7, ls=":", zorder=4)
            ax.plot(np.nanmean(o, 0), z, color="k", lw=2.4, label="Argo", zorder=5)
            for s in SYS:
                sel = base & (P.system == s).values
                ax.plot(np.nanmean(m[v + "p"][sel], 0), z, color=COL[s], lw=1.5 if s != "persistence" else 1.3,
                        ls="--" if s == "persistence" else "-", label=LAB[s])
            ax.set_title(f"{'abcdef'[3 * row + c]}) {kd}s - {v if v != 'D' else SIG0}", fontsize=8.5); ax.set_ylim(505, 0)
            if row == 1:
                ax.set_xlabel(xl, fontsize=8)
            if row == 0 and c == 0:
                ax.text(0.03, 50, "near-surface" + chr(10) + "0-100 m", transform=ax.get_yaxis_transform(), ha="left",
                        va="center", fontsize=6.5, color=MUTED)
                ax.text(0.03, 250, "subsurface" + chr(10) + "100-400 m", transform=ax.get_yaxis_transform(), ha="left",
                        va="center", fontsize=6.5, color=MUTED)
    for ax in axs[:, 0]: ax.set_ylabel("depth (m)")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=8, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.04, 1, 1)); fig.savefig(f"{dst}/fig2_composites.png", dpi=200); plt.close(fig)


def _float_sums(g, f):
    """per-float sums of obs*fc and obs^2 (for a through-origin slope), indexed by float"""
    t = pd.DataFrame({"fl": g.platform_number.values, "of": g.band_obs.values * g[f].values, "oo": g.band_obs.values ** 2})
    return t.groupby("fl")[["of", "oo"]].sum()


def strength_diffs(out):
    """strength (through-origin slope of forecast on observed band anomaly) of each system minus persistence, by
    eddy type, sampling and lead group; 95% float bootstrap resampling the same floats for both. Cached to CSV."""
    f = f"{out}/s8_strength_diff.csv"
    if os.path.exists(f):
        return pd.read_csv(f)
    P = pd.read_csv(f"{out}/s7_eval_pairs.csv"); rows = []
    for kd in ["anticyclone", "cyclone"]:
        for samp, col in [("point", "band_point"), ("shifted", "band_shifted")]:
            for lg in LEADS:
                g = P[(P.kind == kd) & ((P.lead_group == lg) | (lg == "all"))].dropna(subset=["band_obs", col])
                if samp == "shifted":
                    g = g[g.matched]
                ref = _float_sums(g[g.system == "persistence"], col)
                for s in FC:
                    a = _float_sums(g[g.system == s], col)
                    ids = a.index.union(ref.index); A, R = a.reindex(ids, fill_value=0), ref.reindex(ids, fill_value=0)
                    w = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=2000)
                    d = (w @ A.of.values) / (w @ A.oo.values) - (w @ R.of.values) / (w @ R.oo.values)
                    v = A.of.sum() / A.oo.sum() - R.of.sum() / R.oo.sum()
                    rows.append(dict(kind=kd, sampling=samp, leads=lg, system=s, strength=A.of.sum() / A.oo.sum(),
                                     diff=v, lo=np.percentile(d, 2.5), hi=np.percentile(d, 97.5)))
    D = pd.DataFrame(rows); D.to_csv(f, index=False); return D


def _heat(ax, M, sig, txt, vmax, title):
    """one heatmap panel: rows = forecast systems, columns = lead groups; text in every cell"""
    im = ax.imshow(M, cmap=DIV, vmin=-vmax, vmax=vmax, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if np.isnan(M[i, j]):
                ax.text(j, i, "n/a", ha="center", va="center", fontsize=7, color=MUTED); continue
            strong = abs(M[i, j]) > 0.55 * vmax
            ax.text(j, i, txt[i][j] + ("*" if sig[i, j] else ""), ha="center", va="center", fontsize=7.5,
                    color="white" if strong else INK, fontweight="bold" if sig[i, j] else "normal")
    ax.set_xticks(range(len(LEADS))); ax.set_xticklabels(["1-3 d", "4-6 d", "7-9 d", "all"])
    ax.set_yticks(range(len(FC))); ax.set_yticklabels([LAB[s] for s in FC])
    ax.axvline(2.5, color="white", lw=3)  # set the all-lead column apart
    ax.set_title(title); ax.tick_params(length=0)
    for sp in ax.spines.values(): sp.set_visible(False)
    return im


def fig_strength(out, dst):
    """fig3: strength at the surface (eddy-scale sea level eta' vs DUACS) and below it (100-400 m T' vs Argo) on the
    same in-eddy profiles (point sampling), by system and lead group: through-origin slope, 1 = full observed anomaly"""
    J = pd.read_csv(f"{out}/s7j_pairs.csv").dropna(subset=["eta_o", "eta_f", "To", "Tf"])
    J["lg"] = pd.cut(J.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"]).astype(str)
    sl = lambda o, f: (o * f).sum() / (o ** 2).sum()
    rows = [dict(kind=kd, system=s_, leads=lg, surface=sl(h.eta_o, h.eta_f), subsurface=sl(h.To, h.Tf))
            for (kd, s_), g in J[J.kind != "outside"].groupby(["kind", "system"])
            for lg in LEADS for h in [g if lg == "all" else g[g.lg == lg]]]
    S = pd.DataFrame(rows); S.to_csv(f"{out}/s8_surface_subsurface_strength.csv", index=False)
    SEQ = LinearSegmentedColormap.from_list("seq", ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"])
    fig, axs = plt.subplots(2, 2, figsize=(7, 5.8), gridspec_kw=dict(wspace=0.08, hspace=0.45))
    for i, kd in enumerate(["anticyclone", "cyclone"]):
        for j, (col, name) in enumerate([("surface", "SURFACE" + chr(10) + "sea level vs DUACS"), ("subsurface", "BELOW SURFACE" + chr(10) + "100-400 m temperature vs Argo")]):
            ax = axs[i, j]; g = S[S.kind == kd].set_index(["system", "leads"])
            M = np.array([[g[col].get((s, l), np.nan) for l in LEADS] for s in SYS])
            im = ax.imshow(M, cmap=SEQ, vmin=0.7, vmax=1.0, aspect="auto")
            for a in range(M.shape[0]):
                for b in range(M.shape[1]):
                    ax.text(b, a, "n/a" if np.isnan(M[a, b]) else f"{M[a, b]:.2f}", ha="center", va="center", fontsize=7.5,
                            color="white" if M[a, b] > 0.86 else INK)
            ax.set_xticks(range(len(LEADS))); ax.set_xticklabels(["1-3 d", "4-6 d", "7-9 d", "all"])
            ax.set_yticks(range(len(SYS))); ax.set_yticklabels([LAB[s] for s in SYS] if j == 0 else [])
            ax.axvline(2.5, color="white", lw=3); ax.axhline(4.5, color="white", lw=3)  # set apart 'all' and persistence
            ax.set_title(f"{kd}s - {name}", fontsize=8.5); ax.tick_params(length=0)
            for sp in ax.spines.values(): sp.set_visible(False)
    cb = fig.colorbar(im, ax=axs, shrink=0.75, pad=0.02, extend="min")
    cb.set_label("strength (1 = full observed anomaly)", fontsize=8); cb.outline.set_visible(False)
    fig.savefig(f"{dst}/fig3_strength.png", dpi=200, bbox_inches="tight"); plt.close(fig)


def fig_win(out, dst):
    W = pd.read_csv(f"{out}/s7i_win_vs_persistence.csv")
    fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.5), sharey=True)
    for ax, kd in zip(axs, ["anticyclone", "cyclone", "outside"]):
        g = W[W.kind == kd].set_index(["system", "leads"])
        get = lambda s, l, c: g.loc[(s, l), c] if (s, l) in g.index else np.nan
        M = np.array([[100 * get(s, l, "win_vs_persistence") - 50 for l in LEADS] for s in FC])
        sig = np.array([[(get(s, l, "lo") > 0.5) or (get(s, l, "hi") < 0.5) for l in LEADS] for s in FC])
        txt = [[f"{100 * get(s, l, 'win_vs_persistence'):.0f}%" for l in LEADS] for s in FC]
        im = _heat(ax, M, sig, txt, 15, {"anticyclone": "inside anticyclones", "cyclone": "inside cyclones", "outside": "outside eddies"}[kd])
    cb = fig.colorbar(im, ax=axs, shrink=0.9, pad=0.02)
    cb.set_label("win rate minus 50%\n(blue: beats persistence)", fontsize=8); cb.outline.set_visible(False)
    fig.savefig(f"{dst}/fig5_win_rate.png", dpi=200, bbox_inches="tight"); plt.close(fig)


def fig_surface(out, dst):
    """fig4: one point per system (all leads, matched eddies): median surface amplitude ratio vs subsurface strength
    (displacement-corrected), 95% float bootstrap on both axes, direct labels."""
    P = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    M = P[P.matched & (P.kind != "outside")].dropna(subset=["band_obs", "band_shifted", "fc_amp_m", "obs_amp_m"]).copy()
    M["ar"] = M.fc_amp_m / M.obs_amp_m
    fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.4), sharey=True)
    pos = {"anticyclone": {"xihe": (0.50, 0.955), "glonet": (0.62, 0.845), "langya": (0.92, 0.845), "wenhai": (0.66, 0.965),
                           "glo12": (0.93, 0.975), "persistence": (0.95, 0.905)},
           "cyclone": {"xihe": (0.75, 0.72), "glonet": (0.70, 0.775), "langya": (1.0, 0.84), "wenhai": (0.76, 0.93),
                       "glo12": (1.0, 0.96), "persistence": (0.84, 0.995)}}
    for ax, kd in zip(axs, ["anticyclone", "cyclone"]):
        ax.axhline(1, color="0.85", lw=0.8); ax.axvline(1, color="0.85", lw=0.8)
        ax.plot([0.3, 1.1], [0.3, 1.1], color="0.85", lw=0.8, ls=":")
        for s in SYS:
            g = M[(M.kind == kd) & (M.system == s)]; fl = g.platform_number.values; ids = np.unique(fl)
            ix = {q: np.flatnonzero(fl == q) for q in ids}
            fn = lambda j: (np.median(g.ar.values[j]), (g.band_obs.values[j] * g.band_shifted.values[j]).sum() / (g.band_obs.values[j] ** 2).sum())
            x, y = fn(np.arange(len(g)))
            bs = np.array([fn(np.concatenate([ix[q] for q in rng.choice(ids, len(ids))])) for _ in range(500)])
            ex, ey = np.percentile(bs[:, 0], [2.5, 97.5]), np.percentile(bs[:, 1], [2.5, 97.5])
            ax.errorbar(x, y, xerr=[[x - ex[0]], [ex[1] - x]], yerr=[[y - ey[0]], [ey[1] - y]], fmt="o", ms=6, color=COL[s],
                        mec="white", mew=1, elinewidth=0.8, ecolor=COL[s], alpha=0.95, capsize=0, zorder=3)
            tx, ty = pos[kd][s]
            ax.annotate(LAB[s], (x, y), xytext=(tx, ty), fontsize=7.5, color=INK, ha="center", va="center",
                        arrowprops=dict(arrowstyle="-", color="0.6", lw=0.6, shrinkA=2, shrinkB=4))
        ax.set_xlim(0.35, 1.05); ax.set_ylim(0.65, 1.02)
        ax.set_title(f"{kd}s (all leads, matched eddies)"); ax.set_xlabel("surface amplitude ratio (forecast / DUACS)")
    axs[0].set_ylabel("subsurface strength\n(displacement-corrected)")
    axs[0].text(0.37, 0.67, "dotted: equal surface and subsurface loss", fontsize=6.5, color=MUTED)
    fig.tight_layout(); fig.savefig(f"{dst}/fig4_surface_subsurface.png", dpi=200); plt.close(fig)


def fig_coupling(out, dst):
    """fig7: SSH-heat coupling slope (forecast vs Argo) and share of subsurface error explained by surface error."""
    C = pd.read_csv(f"{out}/s7j_coupling.csv")
    pr = pd.read_csv(f"{out}/s7j_pairs.csv").dropna(subset=["eta_o", "eta_f", "To", "Tf"])
    pr["de"], pr["dt"] = pr.eta_f - pr.eta_o, pr.Tf - pr.To

    def res_sd(g):
        return g.dt.std() * np.sqrt(1 - np.corrcoef(g.de, g.dt)[0, 1] ** 2)

    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.1))
    for j, kd in enumerate(["anticyclone", "cyclone"]):
        g = C[C.kind == kd].set_index("system").reindex(SYS); x = np.arange(len(SYS)) + (j - 0.5) * 0.3
        rs = []
        for s_ in SYS:
            q = pr[(pr.kind == kd) & (pr.system == s_)].reset_index(drop=True); fl = q.platform_number.values; ids = np.unique(fl)
            ix = {f: np.flatnonzero(fl == f) for f in ids}
            bs = [res_sd(q.iloc[np.concatenate([ix[f] for f in rng.choice(ids, len(ids))])]) for _ in range(300)]
            rs.append((res_sd(q), *np.percentile(bs, [2.5, 97.5])))
        rs = np.array(rs)
        axs[2].errorbar(x, rs[:, 0], yerr=[rs[:, 0] - rs[:, 1], rs[:, 2] - rs[:, 0]], fmt="o", ms=4, capsize=0,
                        color=WARM if kd == "anticyclone" else COLD)
        c = WARM if kd == "anticyclone" else COLD
        axs[0].errorbar(x, g.b_fc, yerr=[g.b_fc - g.b_fc_lo, g.b_fc_hi - g.b_fc], fmt="o", ms=4, capsize=0, color=c, label=f"{kd}s")
        axs[0].hlines(g.b_obs, x - 0.13, x + 0.13, color=c, lw=2, alpha=0.45)
        axs[1].errorbar(x, g.r2_err, yerr=[g.r2_err - g.r2_lo, g.r2_hi - g.r2_err], fmt="o", ms=4, capsize=0, color=c, label=f"{kd}s")
    for ax in axs:
        ax.set_xticks(range(len(SYS))); ax.set_xticklabels([LAB[s] for s in SYS], rotation=30, fontsize=8)
    axs[0].set_ylabel("dT'/d$\\eta$' (°C per cm)"); axs[0].set_title("(a) heat per cm of SSH (bars: Argo + DUACS)")
    axs[1].set_ylabel("R$^2$"); axs[1].set_title("(b) subsurface error explained by surface error")
    axs[2].set_ylabel("residual SD (°C)"); axs[2].set_title("(c) subsurface error not tied to surface error")
    h, l = axs[1].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(f"{dst}/fig7_coupling.png", dpi=200, bbox_inches="tight", pad_inches=0.25); plt.close(fig)


def fig_salinity(out, dst):
    """fig_salinity (manuscript Figure 6): full-year salinity verification, 100-400 m, point sampling (s7s):
    (a) strength (through-origin slope, 1 = full observed anomaly) and (b) RMSE, per system and eddy type, with 95%
    float-bootstrap intervals"""
    P = pd.read_csv(f"{out}/s7s_pairs.csv"); m = np.load(f"{out}/s7s_profiles.npz"); z = m["depths"]
    Z = (z >= 100) & (z <= 400)
    o_all, f_all = np.nanmean(m["So"][:, Z], 1), np.nanmean(m["Sp"][:, Z], 1)
    e2_all = np.nanmean((m["Sp"][:, Z] - m["So"][:, Z]) ** 2, 1)
    fig, axs = plt.subplots(1, 2, figsize=(7.5, 3))
    for j, kd in enumerate(["anticyclone", "cyclone"]):
        c = WARM if kd == "anticyclone" else COLD; x = np.arange(len(SYS)) + (j - 0.5) * 0.3
        res = []
        for s in SYS:
            sel = ((P.kind == kd) & (P.system == s)).values & np.isfinite(o_all) & np.isfinite(f_all) & np.isfinite(e2_all)
            ids, inv = np.unique(P.platform_number.values[sel], return_inverse=True)
            sums = [np.bincount(inv, w, len(ids)) for w in (o_all[sel] * f_all[sel], o_all[sel] ** 2, e2_all[sel], np.ones(sel.sum()))]
            W = rng.multinomial(len(ids), np.full(len(ids), 1 / len(ids)), size=1000)
            bs_s, bs_r = (W @ sums[0]) / (W @ sums[1]), np.sqrt((W @ sums[2]) / (W @ sums[3]))
            res.append((sums[0].sum() / sums[1].sum(), *np.percentile(bs_s, [2.5, 97.5]),
                        np.sqrt(sums[2].sum() / sums[3].sum()), *np.percentile(bs_r, [2.5, 97.5])))
        r = np.array(res)
        axs[0].errorbar(x, r[:, 0], yerr=[r[:, 0] - r[:, 1], r[:, 2] - r[:, 0]], fmt="o", ms=4, capsize=0, color=c, label=f"{kd}s")
        axs[1].errorbar(x, r[:, 3], yerr=[r[:, 3] - r[:, 4], r[:, 5] - r[:, 3]], fmt="o", ms=4, capsize=0, color=c, label=f"{kd}s")
    for ax in axs:
        ax.set_xticks(range(len(SYS))); ax.set_xticklabels([LAB[s] for s in SYS], rotation=30, fontsize=8)
    axs[0].axhline(1, color="0.45", lw=0.9, ls="--")
    axs[0].set_ylabel("strength (1 = full observed anomaly)"); axs[0].set_title("(a) salinity strength, 100-400 m")
    axs[1].set_ylabel("RMSE (psu)"); axs[1].set_title("(b) salinity profile RMSE, 100-400 m")
    h, l = axs[1].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", ncol=2, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.93)); fig.savefig(f"{dst}/fig_salinity.png", dpi=200); plt.close(fig)


def fig_steric(out, dst):
    """fig8: steric consistency in two regions (rows), day 1 -> day 7 as an arrow per system: share of eddy-scale SSH
    variance not explained by the forecast's own steric height, and amplitude ratio SD(h')/SD(SSH')."""
    fig, axs = plt.subplots(2, 2, figsize=(7.5, 5.4), sharex=True)
    for row, (tag, reg) in enumerate([("", "Kuroshio Extension"), ("_gs", "Gulf Stream")]):
        R = pd.read_csv(f"{out}/s7n_steric_fields{tag}.csv"); R = R[R["sub"] == "all"].copy(); R["amp"] = R.slope / R.r
        for col, (c, scale) in enumerate([("unexplained", 100), ("amp", 1)]):
            ax = axs[row, col]
            for i, s in enumerate(FC):
                v = []
                for k, dx in ((0, -0.12), (1, 0.12)):
                    a = R[(R.system == s) & (R.k == k)].groupby("start")[c].mean() * scale
                    bs = [a.sample(len(a), replace=True, random_state=n).mean() for n in range(500)]
                    ax.errorbar(i + dx, a.mean(), yerr=[[a.mean() - np.percentile(bs, 2.5)], [np.percentile(bs, 97.5) - a.mean()]],
                                fmt="o" if k == 0 else "s", color=COL[s], mfc="white" if k == 0 else COL[s], ms=5, capsize=0, zorder=3)
                    v.append(a.mean())
                ax.annotate("", xy=(i + 0.12, v[1]), xytext=(i - 0.12, v[0]),
                            arrowprops=dict(arrowstyle="-|>", color=COL[s], lw=1.2, shrinkA=4, shrinkB=4))
            ax.set_title(f"({'abcd'[2 * row + col]}) {reg}: " + ("SSH variance not explained" if col == 0 else "amplitude ratio"), fontsize=9)
            ax.set_ylabel("%" if col == 0 else "SD(steric) / SD(SSH)")
    for ax in axs[1]:
        ax.set_xticks(range(len(FC))); ax.set_xticklabels([LAB[s] for s in FC], fontsize=8)
    axs[0, 0].text(0.02, 0.95, "open: day 1  →  filled: day 7 (LangYa day 6)", transform=axs[0, 0].transAxes, fontsize=7, color=MUTED, va="top")
    fig.tight_layout(); fig.savefig(f"{dst}/fig8_steric.png", dpi=200); plt.close(fig)


def fig_rank(out, dst):
    """fig9: rank table: each system's place (1 = best) by surface scores and by subsurface scores, per eddy type;
    darker = better place, arrow = change from surface to subsurface"""
    R = pd.read_csv(f"{out}/s7q_ranks.csv")
    SEQ = LinearSegmentedColormap.from_list("seq", ["#1c5cab", "#86b6ef", "#eef4fc"])
    kinds = ["anticyclone", "cyclone", "all eddies"]
    fig, axs = plt.subplots(1, 3, figsize=(7.6, 2.9), sharey=True)
    for ax, kd in zip(axs, kinds):
        g = R[R.kind == kd].set_index("system").reindex(FC)
        M = g[["surface_rank", "subsurface_rank"]].values
        ax.imshow(M, cmap=SEQ, vmin=1, vmax=5, aspect="auto")
        for i, s in enumerate(FC):
            for j in range(2):
                ax.text(j, i, f"{M[i, j]:g}", ha="center", va="center", fontsize=10, fontweight="bold",
                        color="white" if M[i, j] <= 2.5 else INK)
            d = M[i, 0] - M[i, 1]   # positive = better place below the surface
            if abs(d) >= 1:
                ax.text(0.5, i, "▲" if d > 0 else "▼", ha="center", va="center", fontsize=14,
                        color="#1c8a4a" if d > 0 else "#c0392b")
        t = g.iloc[0]
        ax.set_title(f"{kd if kd == 'all eddies' else kd + 's'}\nKendall τ {t.tau:+.2f} [{t.tau_lo:+.2f}, {t.tau_hi:+.2f}]", fontsize=8.5)
        ax.set_xticks([0, 1]); ax.set_xticklabels(["surface\n(DUACS)", "below surface\n(Argo)"], fontsize=8)
        ax.set_yticks(range(len(FC))); ax.set_yticklabels([LAB[s] for s in FC]); ax.tick_params(length=0)
        ax.axvline(0.5, color="white", lw=6)
        for sp in ax.spines.values(): sp.set_visible(False)
    fig.text(0.5, 0.02, "place 1 = best of five (ties share a place); ▲/▼ = moves up/down by one place or more below the surface",
             ha="center", fontsize=7, color=MUTED)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(f"{dst}/fig9_rank.png", dpi=200, bbox_inches="tight", pad_inches=0.08); plt.close(fig)


def fig_schematic(out, dst):
    """fig_schematic (manuscript Figure 2): how forecasts are compared with Argo. (a) plan view: observed eddy (DUACS
    contour), the matched forecast eddy, an Argo profile, point sampling and displacement-corrected sampling;
    (b) section: sea-level bump, isotherms, the Argo column and the depth layers used."""
    from matplotlib.patches import Circle, FancyArrowPatch
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.6, 3.5), gridspec_kw=dict(width_ratios=[1, 1.25]))
    # (a) plan view
    oc, R, fc, Rf = np.array([0.0, 0.0]), 1.0, np.array([0.55, 0.25]), 0.8
    a.add_patch(Circle(oc, R, fill=False, ec=WARM, lw=1.8)); a.add_patch(Circle(fc, Rf, fill=False, ec=COL["xihe"], lw=1.6, ls="--"))
    a.plot(*oc, "+", color=WARM, ms=9, mew=1.5); a.plot(*fc, "+", color=COL["xihe"], ms=9, mew=1.5)
    argo = np.array([-0.45, 0.35]); dc = fc + (argo - oc) * Rf / R
    a.plot(*argo, "o", color="k", ms=7, zorder=5)
    a.plot(*argo, "s", mfc="none", mec=COL["glo12"], ms=13, mew=1.6, zorder=4)
    a.plot(*dc, "D", color=COL["glonet"], ms=7, zorder=5)
    a.add_patch(FancyArrowPatch(argo, dc, arrowstyle="-|>", mutation_scale=10, color=COL["glonet"], lw=1.2, ls=(0, (3, 2))))
    a.text(-0.45, 0.62, "Argo profile", ha="center", fontsize=7.5)
    a.text(-1.05, -0.25, "point sample:" + chr(10) + "forecast at the" + chr(10) + "Argo position", fontsize=7, color=COL["glo12"], ha="left")
    a.text(dc[0] + 0.08, dc[1] + 0.12, "displacement-" + chr(10) + "corrected sample", fontsize=7, color=COL["glonet"])
    a.text(0, -1.17, "observed eddy (DUACS contour, radius R)", ha="center", fontsize=7, color=WARM)
    a.text(1.45, -0.95, "forecast eddy" + chr(10) + "(same sign, center" + chr(10) + "within R)", ha="center", fontsize=7, color=COL["xihe"])
    a.set_xlim(-1.35, 1.75); a.set_ylim(-1.3, 1.3); a.set_aspect(1); a.axis("off")
    a.set_title("(a) plan view: where the forecast is sampled", fontsize=8.5)
    # (b) vertical section through an anticyclone
    x = np.linspace(-2, 2, 200); bump = np.exp(-x ** 2)
    b.axhspan(0, 100, color="#e8f3fc", zorder=0); b.axhspan(100, 400, color="0.93", zorder=0)
    for d0 in (60, 140, 220, 300, 380, 460):
        b.plot(x, d0 + 90 * bump * np.sin(np.pi * d0 / 541) ** 0.5, color="0.45", lw=0.8)
    b.plot(x, -45 - 30 * bump, color=COL["glo12"], lw=1.8, clip_on=False)
    b.text(1.95, -22, "sea level η' (DUACS / forecast SSH)", ha="right", fontsize=7, color=COL["glo12"])
    b.plot([-0.45, -0.45], [0, 500], color="k", lw=2.2); b.plot(-0.45, 0, "o", color="k", ms=6, clip_on=False)
    b.text(-0.53, 490, "Argo column" + chr(10) + "10-500 m", ha="right", va="bottom", fontsize=7)
    for y, t in ((50, "near-surface 0-100 m"), (250, "strength, accuracy, ranking" + chr(10) + "100-400 m"), (470, "400-500 m")):
        b.text(1.95, y, t, ha="right", va="center", fontsize=7, color=MUTED)
    b.text(-1.95, 525, "forecast column 0-541 m (all 52 runs)", fontsize=7, color=MUTED, va="center")
    b.text(0.05, 330, "isotherms", fontsize=7, color="0.35")
    b.set_ylim(541, -95); b.set_xlim(-2, 2); b.set_xticks([])
    b.set_ylabel("depth (m)"); b.set_yticks([0, 100, 200, 300, 400, 500])
    for sp in ("top", "right", "bottom"): b.spines[sp].set_visible(False)
    b.set_title("(b) section: anomaly = profile - (WOA23 + outside-eddy Argo)", fontsize=8.5)
    fig.tight_layout(); fig.savefig(f"{dst}/fig_schematic.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    out, dst, *duacs = sys.argv[1:]
    os.makedirs(dst, exist_ok=True)
    if duacs:
        fig_map(out, dst, duacs)
    for fn in (fig_schematic, fig_composites, fig_strength, fig_surface, fig_win, fig_coupling, fig_salinity, fig_steric, fig_rank):
        fn(out, dst); print(fn.__name__, "done", flush=True)
