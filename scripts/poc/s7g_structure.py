"""S7g: the plan items still missing for 2024 temperature, all from s7_eval outputs (no download).
  A. Core depth: is the forecast eddy shallower or deeper than observed? Composite (not per-pair, which is biased by
     core offsets) depth of max |anomaly| and anomaly-weighted mean depth (centroid), 100-400 m, forecast minus Argo,
     95% CI by float bootstrap. Same pairs for forecast and Argo.
  B. Surface vs subsurface for the same eddies (proposal by-product): matched pairs, surface amplitude ratio
     (forecast eddy zos amplitude / observed DUACS amplitude) against the subsurface band slope.
  C. Class-4-style RMSE and bias of temperature at all Argo profiles, 100-400 m, by system and lead.
Reads s7_eval_pairs.csv and s7_eval_profiles.npz (rows match).

  python scripts/poc/s7g_structure.py data/poc2
"""
import sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr

SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
rng = np.random.default_rng(0)
NB = 1000


def shape(m, z):
    """depth of max |anomaly| and |anomaly|-weighted mean depth, along the last axis"""
    a = np.abs(m)
    return z[np.argmax(a, axis=-1)], (a * z).sum(-1) / a.sum(-1)


def composite_shape(Ao, Af, fl, z):
    """forecast-minus-Argo core depth and centroid, with float-bootstrap 2.5/97.5 percentiles"""
    ids, inv = np.unique(fl, return_inverse=True)
    So, Sf = np.zeros((len(ids), len(z))), np.zeros((len(ids), len(z)))
    np.add.at(So, inv, Ao); np.add.at(Sf, inv, Af)
    n = np.bincount(inv).astype(float)
    cnt = np.stack([np.bincount(rng.integers(0, len(ids), len(ids)), minlength=len(ids)) for _ in range(NB)])
    out = []
    for W in (np.ones((1, len(ids))), cnt):
        mo, mf = W @ So / (W @ n)[:, None], W @ Sf / (W @ n)[:, None]
        (ko, co), (kf, cf) = shape(mo, z), shape(mf, z)
        out.append((ko, kf - ko, co, cf - co))
    (ko, dk, co, dc), (_, bk, _, bc) = out
    return ko[0], dk[0], np.percentile(bk, [2.5, 97.5]), co[0], dc[0], np.percentile(bc, [2.5, 97.5])


def main(out):
    pairs = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    P = np.load(f"{out}/s7_eval_profiles.npz")
    assert len(P["Ao"]) == len(pairs)
    D = P["depths"]; Z = (D >= 100) & (D <= 400); z = D[Z].astype(float)
    Ao, Ap, As = P["Ao"][:, Z], P["Ap"][:, Z], P["As"][:, Z]
    lines = []
    say = lambda s="": (print(s), lines.append(s))

    say("== A. CORE DEPTH from composites, 100-400 m (forecast minus Argo, m; + = deeper) [95% CI by float]")
    for kd in ["anticyclone", "cyclone"]:
        for lg in ["all", "1-3", "4-6", "7-9"]:
            for samp, Af in (("point", Ap), ("shifted", As)):
                say(f"-- {kd}, lead {lg}, {samp}")
                for s in SYSTEMS:
                    sel = ((pairs.system == s) & (pairs.kind == kd) & ((pairs.lead_group == lg) if lg != "all" else True)).values
                    if samp == "shifted":
                        sel &= pairs.matched.values
                    sel &= np.isfinite(Ao).all(1) & np.isfinite(Af).all(1)
                    if sel.sum() < 20:
                        continue
                    ko, dk, ck, co, dc, cc = composite_shape(Ao[sel], Af[sel], pairs.platform_number.values[sel], z)
                    say(f"   {s:11s} n={sel.sum():4d}  Argo core {ko:3.0f} m, error {dk:+4.0f} [{ck[0]:+4.0f}, {ck[1]:+4.0f}]   "
                        f"Argo centroid {co:3.0f} m, error {dc:+5.1f} [{cc[0]:+5.1f}, {cc[1]:+5.1f}]")

    say("\n== B. SURFACE vs SUBSURFACE for the same eddies (matched pairs, shifted sampling)")
    M = pairs[pairs.matched & (pairs.kind != "outside")].copy()
    M["amp_ratio"] = M.fc_amp_m / M.obs_amp_m
    slope = lambda g: (g.band_obs * g.band_shifted).sum() / (g.band_obs ** 2).sum()
    rows = []
    for (kd, s, lg), g in M.dropna(subset=["band_obs", "band_shifted", "amp_ratio"]).groupby(["kind", "system", "lead_group"]):
        rows.append(dict(kind=kd, system=s, leads=lg, n=len(g), surface_amp_ratio=g.amp_ratio.median(),
                         centre_err_km=g.centre_err_km.median(), subsurface_slope=slope(g)))
    T = pd.DataFrame(rows)
    say(T.round(2).to_string(index=False))
    for kd, g in T.groupby("kind"):
        r = spearmanr(g.surface_amp_ratio, g.subsurface_slope)
        say(f"{kd}: across system x lead group, Spearman(surface amp ratio, subsurface slope) = {r.correlation:+.2f} (p={r.pvalue:.2f}, n={len(g)})")
    say("Pairs binned by surface amplitude ratio (terciles, all systems pooled): subsurface slope [95% CI by float]")
    for kd in ["anticyclone", "cyclone"]:
        g = M[(M.kind == kd)].dropna(subset=["band_obs", "band_shifted", "amp_ratio"]).copy()
        g["bin"] = pd.qcut(g.amp_ratio, 3, labels=["low", "mid", "high"])
        for b, h in g.groupby("bin"):
            fl = h.platform_number.values; uf = np.unique(fl)
            bs = [slope(h[np.isin(fl, rng.choice(uf, len(uf)))]) for _ in range(300)]
            say(f"   {kd:11s} surface amp ratio {b:4s} (median {h.amp_ratio.median():.2f}, n={len(h)}): "
                f"slope {slope(h):.2f} [{np.percentile(bs, 2.5):.2f}, {np.percentile(bs, 97.5):.2f}]")
    T.to_csv(f"{out}/s7g_surface_vs_subsurface.csv", index=False)

    say("\n== C. Temperature RMSE / bias at all Argo profiles, 100-400 m, by lead 1-9 (Class-4 style)")
    E = Ap - Ao
    for s in SYSTEMS:
        r = [np.sqrt(np.nanmean(E[(pairs.system == s).values & (pairs.lead == L).values] ** 2)) for L in range(1, 10)]
        b = np.nanmean(E[(pairs.system == s).values])
        say(f"   {s:11s} RMSE {' '.join(f'{x:.2f}' for x in r)}   bias {b:+.2f} C")

    open(f"{out}/s7g_structure.txt", "w").write("\n".join(lines))

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 2, figsize=(10, 4.5), sharey=True)
    for ax, kd in zip(axs, ["anticyclone", "cyclone"]):
        for s in SYSTEMS:
            g = T[(T.kind == kd) & (T.system == s)]
            ax.plot(g.surface_amp_ratio, g.subsurface_slope, "o-", label=s)
        ax.axhline(1, color="0.7", lw=0.8); ax.axvline(1, color="0.7", lw=0.8)
        ax.set_title(f"{kd} (points: lead 1-3, 4-6, 7-9)"); ax.set_xlabel("surface amplitude ratio (forecast / DUACS)")
    axs[0].set_ylabel("subsurface strength (band slope, shifted)"); axs[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{out}/s7g_surface_vs_subsurface.png", dpi=120)


if __name__ == "__main__":
    main(sys.argv[1])
