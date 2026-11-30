"""S7 (v2) evaluation, run on the saved fields of S5 v2 and the eddies of S6 v2.

Known risks and how this script handles them
- Unequal information age: AI runs start from the GLO12 nowcast of start-1; the GLO12 file's first day is start.
  Every system is scored at the same lead = valid date minus its own initial date (1-9 days).
- Persistence: the AI initial state (nowcast of start-1) held fixed, so it shares the AI lead definition.
- Double penalty (horizontal): besides sampling at the profile point, each forecast is also sampled at the same
  position relative to its own matching eddy (shifted by the centre offset and scaled by the radius ratio).
- Double penalty (vertical) / measure choice: primary measures are the 100-400 m band composite ratio and the
  regression slope; the per-pair core ratio is secondary. A synthetic perfect forecast checks each measure.
- Anomaly reference: WOA23 + local Argo background (primary); WOA23 only and WOA23 + the forecast's own
  background as sensitivity.
- Statistics: block bootstrap by float; paired system differences on common pairs; Holm correction.
- Leakage: only Argo measured after each system's initial date is scored (lead >= 1).

  python scripts/poc/s7_eval.py data/poc2 data/pilot/argo_2024_eddy_class_pet.csv
"""
import glob, os, sys
import numpy as np, pandas as pd, xarray as xr
from scipy.interpolate import RegularGridInterpolator
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS, load_profiles, to_depths
from s5_extract import unpack, T_SCALE
from s5b_steric_extract import S_SCALE, S_OFFSET
from s7_metrics import climatology_at, background, measures

BAND = (DEPTHS >= 100) & (DEPTHS <= 400)
SYSTEMS = ["glo12", "wenhai", "xihe", "glonet", "langya", "persistence"]
rng = np.random.default_rng(0)


def km_offset(lon, lat, lon0, lat0):
    return (lon - lon0) * 111.32 * np.cos(np.deg2rad(lat0)), (lat - lat0) * 110.57


def from_km(dx, dy, lon0, lat0):
    return lon0 + dx / (111.32 * np.cos(np.deg2rad(lat0))), lat0 + dy / 110.57


HIRA_KM = 25.0  # neighbourhood radius for HiRA (Crocker et al. 2020)
_o = np.arange(-HIRA_KM, HIRA_KM + 0.1, HIRA_KM / 2)
HIRA_OFFSETS = [(dx, dy) for dx in _o for dy in _o if np.hypot(dx, dy) <= HIRA_KM + 1e-6]  # 13 members


def sample(field, depth, lat, lon, pts, depths=DEPTHS):
    """field (depth, lat, lon) -> values on `depths` at pts [(lat, lon)]; trilinear, NaN outside the data."""
    f = RegularGridInterpolator((depth, lat, lon), field, bounds_error=False, fill_value=np.nan)
    pts = np.asarray(pts, float).reshape(-1, 2)
    q = np.column_stack([np.repeat(depths[None, :], len(pts), 0).ravel(),
                         np.repeat(pts[:, 0], len(depths)), np.repeat(pts[:, 1], len(depths))])
    out = f(q).reshape(len(pts), len(depths))
    out[out < -2.5] = np.nan  # physically impossible sea-water temperature (seen at some GLONET coast points)
    return out


def hira_band(field, depth, lat, lon, pts):
    """HiRA pseudo-ensemble: 100-400 m band-mean temperature at 13 points within HIRA_KM of each profile."""
    members = []
    for dx, dy in HIRA_OFFSETS:
        p = [(la + dy / 110.57, lo + dx / (111.32 * np.cos(np.deg2rad(la)))) for la, lo in pts]
        members.append(np.nanmean(sample(field, depth, lat, lon, p, DEPTHS[BAND]), axis=1))
    return np.array(members).T  # (n_profiles, 13)


def crps_ens(ens, y):
    """CRPS of an ensemble against a scalar observation (NaN members ignored)."""
    e = ens[np.isfinite(ens)]
    if len(e) < 5 or not np.isfinite(y):
        return np.nan
    return np.mean(np.abs(e - y)) - 0.5 * np.mean(np.abs(e[:, None] - e[None, :]))


def rg_anomaly_at(meta, rg_dir):
    """Roemmich-Gilson monthly Argo temperature anomaly (vs 2004-2018) at each profile on DEPTHS.
    shortcut: dbar taken as m and RG (2004-2018 base) added to WOA23 (1991-2020 base); both offsets are small
    against eddy anomalies of 1 C and identical for observations and forecasts."""
    out = np.full((len(meta), len(DEPTHS)), np.nan)
    for (y, mth), g in meta.groupby([meta.day.dt.year, meta.day.dt.month]):
        ds = xr.open_dataset(f"{rg_dir}/RG_ArgoClim_{y}{mth:02d}_2019.nc", decode_times=False)
        a = ds.ARGO_TEMPERATURE_ANOMALY.isel(TIME=0).rename(PRESSURE="depth", LATITUDE="lat", LONGITUDE="lon")
        lon = np.where(g.longitude.values < a.lon.min().item(), g.longitude.values + 360, g.longitude.values)
        v = a.interp(lat=xr.DataArray(g.latitude.values, dims="p"), lon=xr.DataArray(lon, dims="p")).interp(depth=DEPTHS)
        out[meta.index.get_indexer(g.index)] = v.transpose("p", "depth").values
    return out


def build_pairs(out, meta, obs, eddies, starts=None, systems=None, fc_dir="fc", var="T"):
    """One row per (system, profile, lead) with forecast profiles at the point and, if matched, shifted.
    starts / systems: optional subsets (used by s7l_depth_sensitivity).
    fc_dir / var: read another store, e.g. the full-column files fc_full/{system}_{date}_{T|S}.npz (s5c)."""
    rows, Tp, Ts, Hb = [], [], [], []
    day_rows = {d: g for d, g in meta.groupby("day")}
    for system in systems or SYSTEMS:
        src = "nowcast" if system == "persistence" else system
        pattern = f"{out}/{fc_dir}/{src}_*.npz" if fc_dir == "fc" else f"{out}/{fc_dir}/{src}_*_{var}.npz"
        for f in sorted(glob.glob(pattern)):
            start = pd.Timestamp(os.path.basename(f).split("_")[1][:8])
            if starts is not None and start not in starts:
                continue
            m = np.load(f)
            T = unpack(m["T"], T_SCALE) if var == "T" else unpack(m["S"], S_SCALE) + S_OFFSET
            times = pd.to_datetime(m["times"])
            ic = start if system == "glo12" else start - pd.Timedelta(days=1)
            # lead 0 (initial state) exists for GLO12 and persistence only; it is a method check, never scored
            for lead in range(0 if system in ("glo12", "persistence") else 1, 10):
                valid = ic + pd.Timedelta(days=lead)
                if system == "persistence":
                    k, ed_day = 0, ic  # frozen initial field and its eddies
                else:
                    hit = np.flatnonzero(times == valid)
                    if not len(hit):
                        continue
                    k, ed_day = int(hit[0]), valid
                prof = day_rows.get(valid)
                if prof is None:
                    continue
                ed = eddies[(eddies.system == src) & (eddies.start == int(f"{start:%Y%m%d}")) & (eddies.valid == ed_day.date())]
                pts, spts, info = [], [], []
                for i, r in prof.iterrows():
                    key = (int(r.platform_number), int(r.cycle_number))
                    o = obs.get(key)
                    shifted, d_km, matched, fc_amp = (r.latitude, r.longitude), np.nan, False, np.nan
                    if o is not None and o["kind"] != "outside":
                        cand = ed[ed.sign == (1 if o["kind"] == "anticyclone" else -1)]
                        if len(cand):
                            dx, dy = km_offset(cand.lon.values, cand.lat.values, o["lon_c"], o["lat_c"])
                            dist = np.hypot(dx, dy); j = int(np.argmin(dist))
                            if dist[j] <= o["radius"]:  # forecast centre inside the observed eddy: same eddy
                                c = cand.iloc[j]; s = float(np.clip(c.radius_km / o["radius"], 0.5, 2.0))
                                px, py = km_offset(r.longitude, r.latitude, o["lon_c"], o["lat_c"])
                                lo2, la2 = from_km(px * s, py * s, c.lon, c.lat)
                                shifted, d_km, matched, fc_amp = (la2, lo2), dist[j], True, c.amp_m
                    pts.append((r.latitude, r.longitude)); spts.append(shifted)
                    info.append(dict(system=system, start=start.date(), lead=lead, row=i, kind=o["kind"] if o else "outside",
                                     platform_number=key[0], matched=matched, centre_err_km=d_km, fc_amp_m=fc_amp,
                                     obs_amp_m=o["amp"] if o else np.nan))
                Tp.append(sample(T[k], m["depth"], m["lat"], m["lon"], pts))
                Ts.append(sample(T[k], m["depth"], m["lat"], m["lon"], spts))
                Hb.append(hira_band(T[k], m["depth"], m["lat"], m["lon"], pts))
                rows += info
        print(system, "pairs so far", len(rows), flush=True)
    return pd.DataFrame(rows), np.concatenate(Tp), np.concatenate(Ts), np.concatenate(Hb)


def band(A):
    return np.nanmean(A[:, BAND], axis=1)


def stats(bo, bf):
    ok = np.isfinite(bo) & np.isfinite(bf)
    if ok.sum() < 5:
        return np.nan, np.nan
    return np.mean(bf[ok]) / np.mean(bo[ok]), np.sum(bo[ok] * bf[ok]) / np.sum(bo[ok] ** 2)


def boot(groups_fn, floats, n=1000):
    out = []
    for _ in range(n):
        out.append(groups_fn(rng.choice(floats, len(floats), replace=True)))
    return np.array(out)


def holm(p):
    order = np.argsort(p); adj = np.empty(len(p)); run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1, (len(p) - rank) * p[i])); adj[i] = run
    return adj


def main(out, obs_class, rg_dir="data/obs/rg"):
    meta = load_profiles(out).reset_index(drop=True)
    Tobs = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)["T"]
    cls = pd.read_csv(obs_class)
    strong = (cls.radius_pet >= 50) & (cls.amp_pet >= 0.05) & cls.kind_pet.isin(["anticyclone", "cyclone"])
    obs = {(int(r.platform_number), int(r.cycle_number)):
           dict(kind=r.kind_pet if s else "outside", lon_c=r.lon_c_pet, lat_c=r.lat_c_pet, radius=r.radius_pet, amp=r.amp_pet)
           for (_, r), s in zip(cls.iterrows(), strong)}
    kinds = np.array([obs.get((int(p), int(c)), {"kind": "outside"})["kind"] for p, c in zip(meta.platform_number, meta.cycle_number)])
    clim = climatology_at(meta, xr.open_dataset(f"{out}/woa23_theta.nc"))
    # Primary reference: WOA23 + local background from outside-eddy Argo profiles (eddy-free by construction).
    # The Roemmich-Gilson monthly field was tested as the background but in this dense-Argo region it keeps about
    # half of each eddy's own anomaly (+1.4-1.9 C at anticyclone profiles vs +0.5-0.9 C outside), so it is kept
    # only as a sensitivity reference (column slope_ref_rg).
    C = clim + background(meta, Tobs - clim, kinds)
    Aobs = Tobs - C
    rg = rg_anomaly_at(meta, rg_dir)
    C_loc = clim + np.where(np.isfinite(rg), rg, 0.0)

    eddies = pd.read_csv(f"{out}/s6_eddies.csv"); eddies["valid"] = pd.to_datetime(eddies.valid).dt.date
    pairs, Tp, Ts, Hb = build_pairs(out, meta, obs, eddies)
    lead0 = pairs[(pairs.lead == 0) & (pairs.kind != "outside")]
    keep = (pairs.lead >= 1).values
    pairs, Tp, Ts, Hb = pairs[keep].reset_index(drop=True), Tp[keep], Ts[keep], Hb[keep]
    # full-year runs are stored lite (90-460 m); cut the Q1 full-depth runs the same way so every run counts alike (edge levels 90, 460 m fall between lite model levels)
    Tp[:, (DEPTHS < 100) | (DEPTHS > 450)] = np.nan; Ts[:, (DEPTHS < 100) | (DEPTHS > 450)] = np.nan
    rows = pairs.row.values
    pairs["lead_group"] = pd.cut(pairs.lead, [0, 3, 6, 9], labels=["1-3", "4-6", "7-9"])
    Ao_all = Aobs[rows]
    Af = {"point": Tp - C[rows], "shifted": Ts - C[rows]}
    # sensitivity references
    Ao_woa, Af_woa = Tobs[rows] - clim[rows], Tp - clim[rows]
    Ao_loc, Af_loc = Tobs[rows] - C_loc[rows], Tp - C_loc[rows]
    # HiRA: CRPS of the 21-point neighbourhood band-mean temperature against the observed band mean
    obs_band = np.nanmean(Tobs[rows][:, BAND], axis=1)
    pairs["crps"] = [crps_ens(h, y) for h, y in zip(Hb, obs_band)]

    lines = []
    def say(*a):
        s = " ".join(str(x) for x in a); print(s); lines.append(s)

    say("== PASS CHECKS")
    for s, g in lead0.groupby("system"):
        say(f"lead 0 (initial state vs same-day observed eddies) {s}: matched {100 * g.matched.mean():.0f}%, "
            f"median centre error {g.centre_err_km.median():.0f} km  <- method floor for position error")
    for k in ["anticyclone", "cyclone", "outside"]:
        a = np.nanmean(Aobs[kinds == k], 0)
        say(f"observed {k:11s} n={int((kinds == k).sum()):4d} band anomaly {np.nanmean(a[BAND]):+.2f} C, max |anom| at {int(DEPTHS[np.nanargmax(np.abs(a))])} m")
    e = Aobs[kinds != "outside"]; noise = rng.normal(0, 0.5, e.shape)
    say("synthetic perfect forecast + 0.5 C noise: band ratio %.2f, slope %.2f" % stats(band(e), band(e + noise)))
    for s in ["persistence", "glo12"]:
        sel = pairs.system.values == s
        rm = [np.sqrt(np.nanmean((Tp[sel & (pairs.lead.values == L)] - Tobs[rows[sel & (pairs.lead.values == L)]]) ** 2)) for L in range(1, 10)]
        say(f"{s} RMSE by lead 1-9:", np.round(rm, 2))
    for s in SYSTEMS:
        sub = pairs[(pairs.system == s) & (pairs.kind != "outside")]
        say(f"{s:11s} in-eddy pairs {len(sub):4d}, matched forecast eddy {100 * sub.matched.mean():.0f}%, median centre error {sub.centre_err_km.median():.0f} km")

    say("\n== STRENGTH (band 100-400 m): composite ratio / slope [95% CI by float]")
    summary = []
    for kd in ["anticyclone", "cyclone"]:
        for lg in ["1-3", "4-6", "7-9", "all"]:
            base = (pairs.kind == kd) & ((pairs.lead_group == lg) if lg != "all" else True)
            for samp in ["point", "shifted"]:
                for s in SYSTEMS:
                    sel = (base & (pairs.system == s)).values
                    if samp == "shifted":
                        sel &= pairs.matched.values
                    if sel.sum() < 10:
                        continue
                    bo, bf = band(Ao_all[sel]), band(Af[samp][sel]); fl = pairs.platform_number.values[sel]
                    r, sl = stats(bo, bf)
                    uf = np.unique(fl)
                    bs = boot(lambda pick: stats(*[np.concatenate([x[fl == p] for p in pick]) for x in (bo, bf)])[1], uf)
                    cur = np.nanmedian([measures(a, b)[0] for a, b in zip(Ao_all[sel], Af[samp][sel])])
                    r_woa = stats(band(Ao_woa[sel]), band(Af_woa[sel]))[1] if samp == "point" else np.nan
                    r_loc = stats(band(Ao_loc[sel]), band(Af_loc[sel]))[1] if samp == "point" else np.nan
                    summary.append(dict(kind=kd, leads=lg, sampling=samp, system=s, n=int(sel.sum()), floats=len(uf),
                                        band_ratio=r, slope=sl, slope_lo=np.nanpercentile(bs, 2.5), slope_hi=np.nanpercentile(bs, 97.5),
                                        per_pair_core=cur, slope_ref_woa=r_woa, slope_ref_rg=r_loc))
    S = pd.DataFrame(summary)
    with pd.option_context("display.width", 220, "display.max_rows", 400):
        say(S.round(2).to_string(index=False))

    say("\n== PAIRED DIFFERENCES in slope (same pairs), lead 1-9 and 7-9, point and shifted; Holm-adjusted p")
    comps = [(a, b) for a in ["wenhai", "xihe", "glonet", "langya"] for b in ["glo12", "persistence"]] + [("glo12", "persistence")]
    for kd in ["anticyclone", "cyclone"]:
        for lg in ["all", "7-9"]:
            for samp in ["point", "shifted"]:
                res = []
                for a_, b_ in comps:
                    key = ["platform_number", "lead", "row"]
                    A_ = pairs[(pairs.system == a_) & (pairs.kind == kd)].reset_index()
                    B_ = pairs[(pairs.system == b_) & (pairs.kind == kd)].reset_index()
                    mm = A_.merge(B_, on=key, suffixes=("_a", "_b"))
                    if lg != "all":
                        mm = mm[mm.lead >= 7]
                    if samp == "shifted":
                        mm = mm[mm.matched_a & mm.matched_b]
                    if len(mm) < 10:
                        # GLO12 starts a day after the AI runs, so the same profile never has the same lead in
                        # both: compare the two pair sets unpaired, resampling floats jointly.
                        sa = (pairs.system == a_) & (pairs.kind == kd) & ((pairs.lead >= 7) if lg != "all" else True)
                        sb = (pairs.system == b_) & (pairs.kind == kd) & ((pairs.lead >= 7) if lg != "all" else True)
                        if samp == "shifted":
                            sa &= pairs.matched; sb &= pairs.matched
                        sa, sb = sa.values, sb.values
                        if sa.sum() < 10 or sb.sum() < 10:
                            continue
                        A = (band(Ao_all[sa]), band(Af[samp][sa]), pairs.platform_number.values[sa])
                        Bq = (band(Ao_all[sb]), band(Af[samp][sb]), pairs.platform_number.values[sb])
                        d0 = stats(A[0], A[1])[1] - stats(Bq[0], Bq[1])[1]
                        uf = np.unique(np.r_[A[2], Bq[2]])
                        pick_sl = lambda X, pick: stats(*[np.concatenate([v[X[2] == p] for p in pick]) for v in X[:2]])[1]
                        bs = boot(lambda pick: pick_sl(A, pick) - pick_sl(Bq, pick), uf)
                        p = 2 * min(np.nanmean(bs <= 0), np.nanmean(bs >= 0))
                        res.append([a_, b_ + "*", int(sa.sum()), d0, np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5), p])
                        continue
                    ia, ib = mm["index_a"].values, mm["index_b"].values
                    bo = band(Ao_all[ia]); fa, fb = band(Af[samp][ia]), band(Af[samp][ib]); fl = mm.platform_number.values
                    d0 = stats(bo, fa)[1] - stats(bo, fb)[1]
                    uf = np.unique(fl)
                    bs = boot(lambda pick: (lambda x: stats(x[0], x[1])[1] - stats(x[0], x[2])[1])(
                        [np.concatenate([v[fl == p] for p in pick]) for v in (bo, fa, fb)]), uf)
                    p = 2 * min(np.mean(bs <= 0), np.mean(bs >= 0))
                    res.append([a_, b_, len(mm), d0, np.nanpercentile(bs, 2.5), np.nanpercentile(bs, 97.5), p])
                if res:
                    padj = holm(np.array([r[-1] for r in res]))
                    say(f"-- {kd}, lead {lg}, {samp}")
                    for r, pa in zip(res, padj):
                        say(f"   {r[0]:7s} - {r[1]:11s} n={r[2]:4d}  {r[3]:+.2f} [{r[4]:+.2f}, {r[5]:+.2f}]  p_holm={pa:.2f}")
    say(f"\n== HiRA: CRPS of 100-400 m band-mean temperature, {len(HIRA_OFFSETS)}-point neighbourhood within {HIRA_KM:.0f} km "
        "(lower is better) [95% CI by float]; difference vs persistence (paired for AI, unpaired for GLO12)")
    for kd in ["anticyclone", "cyclone", "outside"]:
        for lg in ["all", "7-9"]:
            say(f"-- {kd}, lead {lg}")
            base = (pairs.kind == kd) & ((pairs.lead >= 7) if lg != "all" else True)
            P = pairs[base & (pairs.system == "persistence")].set_index(["row", "lead"]).crps
            for s in SYSTEMS:
                d = pairs[base & (pairs.system == s)].dropna(subset=["crps"])
                if len(d) < 10:
                    continue
                fl, v = d.platform_number.values, d.crps.values; uf = np.unique(fl)
                bs = boot(lambda pick: np.mean(np.concatenate([v[fl == p] for p in pick])), uf)
                txt = f"   {s:11s} n={len(d):4d}  CRPS {v.mean():.3f} [{np.percentile(bs, 2.5):.3f}, {np.percentile(bs, 97.5):.3f}]"
                if s != "persistence":
                    m = d.set_index(["row", "lead"]).crps.to_frame("a").join(P.rename("b"), how="inner").dropna()
                    if len(m) >= 10:  # paired (AI systems share leads with persistence)
                        fm = d.set_index(["row", "lead"]).loc[m.index].platform_number.values
                        dd = (m.a - m.b).values
                        bd = boot(lambda pick: np.mean(np.concatenate([dd[fm == p] for p in pick])), np.unique(fm))
                        txt += f"   minus persistence {dd.mean():+.3f} [{np.percentile(bd, 2.5):+.3f}, {np.percentile(bd, 97.5):+.3f}] (paired n={len(m)})"
                    else:  # GLO12: no shared profile-lead pairs
                        pv = pairs[base & (pairs.system == "persistence")].dropna(subset=["crps"])
                        pf, pvv = pv.platform_number.values, pv.crps.values
                        bd = boot(lambda pick: np.mean(np.concatenate([v[fl == p] for p in pick])) - np.mean(np.concatenate([pvv[pf == p] for p in pick])),
                                  np.unique(np.r_[fl, pf]))
                        txt += f"   minus persistence {v.mean() - pvv.mean():+.3f} [{np.nanpercentile(bd, 2.5):+.3f}, {np.nanpercentile(bd, 97.5):+.3f}] (unpaired)"
                say(txt)

    S.to_csv(f"{out}/s7_eval_summary.csv", index=False)
    pairs["band_obs"], pairs["band_point"], pairs["band_shifted"] = band(Ao_all), band(Af["point"]), band(Af["shifted"])
    pairs.to_csv(f"{out}/s7_eval_pairs.csv", index=False)  # band_* feed s7e_cluster_ci.py
    np.savez_compressed(f"{out}/s7_eval_profiles.npz", Ao=Ao_all.astype("float32"), Ap=Af["point"].astype("float32"),
                        As=Af["shifted"].astype("float32"), depths=DEPTHS)  # rows match s7_eval_pairs.csv; for s7g
    open(f"{out}/s7_eval_report.txt", "w").write("\n".join(lines))

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 2, figsize=(10, 9), sharey=True)
    for col, kd in enumerate(["anticyclone", "cyclone"]):
        for row_, samp in enumerate(["point", "shifted"]):
            ax = axs[row_, col]
            base = (pairs.kind == kd).values & (pairs.matched.values if samp == "shifted" else True)
            ax.plot(np.nanmean(Ao_all[base & (pairs.system == "glo12").values], 0), DEPTHS, "k", lw=2.5, label="Argo")
            for s in SYSTEMS:
                sel = base & (pairs.system == s).values
                ax.plot(np.nanmean(Af[samp][sel], 0), DEPTHS, label=s)
            ax.axvline(0, color="0.7", lw=0.8); ax.set_title(f"{kd}, {samp} sampling"); ax.invert_yaxis() if col == 0 and row_ == 0 else None
            ax.set_xlabel("theta anomaly (C)")
    axs[0, 0].set_ylabel("depth (m)"); axs[1, 0].set_ylabel("depth (m)"); axs[0, 1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{out}/s7_eval_composites.png", dpi=120)


if __name__ == "__main__":
    main(*sys.argv[1:4])
