"""S7h: example eddy cross-section (proposal figure 4). Picks the observed cyclone with the most Argo profiles within
+-2 days of one day at XiHe lead 7-9, and draws a zonal temperature section (100-450 m) through its centre for each
system and the persistence field, with the Argo profiles overlaid as colour strips at their longitudes.
Local files only.   python scripts/poc/s7h_example_section.py data/poc2 [cyclone|anticyclone]
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import DEPTHS, load_profiles
from s5_extract import unpack, T_SCALE

SRC = [("GLO12", "glo12"), ("WenHai", "wenhai"), ("XiHe", "xihe"), ("GLONET", "glonet"), ("Persistence", "nowcast")]


def main(out, kind="cyclone"):
    pairs = pd.read_csv(f"{out}/s7_eval_pairs.csv")
    meta = load_profiles(out).reset_index(drop=True).merge(
        pd.read_csv(f"{out}/obs_eddy_class.csv"), on=["platform_number", "cycle_number"], how="left")
    Tobs = np.load(f"{out}/argo_profiles.npz", allow_pickle=True)["T"]
    cand = pairs[(pairs.system == "xihe") & (pairs.kind == kind) & (pairs.lead >= 7)].copy()
    cand = cand.join(meta[["day", "lon_c_pet", "lat_c_pet", "radius_pet", "amp_pet"]], on="row")
    best = None
    for _, c in cand.iterrows():  # profiles of the same observed eddy (centre within its radius) within +-2 days
        near = meta[(abs(meta.day - c.day) <= pd.Timedelta(days=2)) & (meta.kind_pet == kind)
                    & (np.hypot((meta.lon_c_pet - c.lon_c_pet) * np.cos(np.radians(c.lat_c_pet)), meta.lat_c_pet - c.lat_c_pet) * 111 <= c.radius_pet)]
        if best is None or near.platform_number.nunique() > best[1].platform_number.nunique():
            best = (c, near)
    c, near = best
    near = near.loc[abs(near.day - c.day).sort_values().index].drop_duplicates("platform_number")  # one profile per float
    start = pd.Timestamp(c.start)
    print(f"{kind} at {c.lon_c_pet:.2f}E {c.lat_c_pet:.2f}N on {c.day.date()}, radius {c.radius_pet:.0f} km, "
          f"amp {100 * c.amp_pet:.0f} cm, {len(near)} Argo profiles, XiHe run {start.date()} lead {c.lead}")

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    Z = (DEPTHS >= 100) & (DEPTHS <= 450)
    vmin, vmax = np.nanpercentile(Tobs[near.index][:, Z], [2, 98]); vmin -= 1; vmax += 1
    fig, axs = plt.subplots(1, 6, figsize=(19, 4.2), sharey=True)
    levels = np.linspace(vmin, vmax, 25)
    ax = axs[0]
    for i, r in near.iterrows():
        ax.scatter(np.full(Z.sum(), r.longitude), DEPTHS[Z], c=Tobs[i][Z], vmin=vmin, vmax=vmax, cmap="magma",
                   s=30, marker="s", edgecolors="k", linewidths=0.3)
    ax.set_title(f"Argo, {len(near)} floats"); ax.set_xlabel("Longitude (°E)"); ax.set_xlim(c.lon_c_pet - 3, c.lon_c_pet + 3)
    for ax, (name, src) in zip(axs[1:], SRC):
        m = np.load(f"{out}/fc/{src}_{start:%Y%m%d}.npz")
        times = pd.to_datetime(m["times"]); k = 0 if src == "nowcast" else int(np.flatnonzero(times == c.day)[0])
        lead = (c.day - (start if name == "GLO12" else start - pd.Timedelta(days=1))).days
        T = unpack(m["T"][k], T_SCALE); j = int(np.argmin(abs(m["lat"] - c.lat_c_pet)))
        lon = m["lon"]; sel = abs(lon - c.lon_c_pet) <= 3
        dz = (m["depth"] >= 90) & (m["depth"] <= 460)
        pc = ax.contourf(lon[sel], m["depth"][dz], T[dz][:, j, sel], levels=levels, cmap="magma", extend="both")
        ax.contour(lon[sel], m["depth"][dz], T[dz][:, j, sel], levels=np.arange(np.floor(vmin), vmax, 1), colors="w", linewidths=0.5)
        ax.plot(near.longitude, np.full(len(near), 105), "kv", ms=4)  # Argo positions
        half = c.radius_pet / (111 * np.cos(np.radians(c.lat_c_pet)))
        for a_ in (ax, axs[0]):
            for x in (c.lon_c_pet - half, c.lon_c_pet + half):
                a_.axvline(x, color="k", ls="--", lw=0.8)
        ax.set_title(f"{name}" + (f", lead {lead} d" if name != "Persistence" else f", held {lead} d"))
        ax.set_xlabel("Longitude (°E)")
    axs[0].invert_yaxis(); axs[0].set_ylabel("Depth (m)")
    fig.colorbar(pc, ax=axs, label="Potential temperature (°C)", shrink=0.9, ticks=np.arange(np.ceil(vmin), vmax, 2))
    fig.suptitle(f"Observed {kind} {c.lon_c_pet:.1f}E {c.lat_c_pet:.1f}N, {c.day.date()} (dashed: DUACS radius; Argo ±2 d, one profile per float, any latitude inside the eddy)")
    fig.savefig(f"{out}/s7h_example_{kind}.png", dpi=120, bbox_inches="tight")


if __name__ == "__main__":
    main(*sys.argv[1:3])
