"""Count 2024 Argo profiles that fall inside satellite-detected mesoscale eddies (Kuroshio Extension box).

Eddy detection is a simplified closed-contour method (in the spirit of Chelton et al. 2011 / py-eddy-tracker):
high-pass SLA, find extrema, and for each extremum take the outermost closed SLA contour that encloses only
that extremum. shortcut: 1 cm contour step and Gaussian high-pass instead of py-eddy-tracker's 2 mm step and
Bessel filter; good enough for a sample-size estimate, use py-eddy-tracker / META3 for the real study.
"""
import glob, sys
import numpy as np, pandas as pd
from scipy.io import netcdf_file
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter
from contourpy import contour_generator
from matplotlib.path import Path

BOX = dict(lat0=25, lat1=45, lon0=130, lon1=170)
STEP = 0.01          # contour interval (m)
RMIN, RMAX = 25.0, 300.0   # effective radius limits (km)
AMIN = 0.01          # minimum amplitude (m)


def load_sla(files):
    times, fields = [], []
    for f in sorted(files):
        with netcdf_file(f, "r", mmap=False) as nc:
            t = nc.variables["time"][:].copy()
            lat = nc.variables["latitude"][:].copy(); lon = nc.variables["longitude"][:].copy()
            v = nc.variables["sla"]
            s = v[:].astype(float)
            fv = getattr(v, "_FillValue", None)
            if fv is not None:
                s[s == fv] = np.nan
            s[np.abs(s) > 10] = np.nan
        times.append(t); fields.append(s)
    t = np.concatenate(times); s = np.concatenate(fields)
    _, idx = np.unique(t, return_index=True)
    return pd.to_datetime(t[idx], unit="s"), lat, lon, s[idx]


def highpass(s, sigma_cells=8):
    ok = np.isfinite(s); z = np.where(ok, s, 0.0)
    w = gaussian_filter(ok.astype(float), sigma_cells); lo = gaussian_filter(z, sigma_cells) / np.maximum(w, 1e-6)
    return np.where(ok, s - lo, np.nan)


def radius_km(poly, lat0):
    x = poly[:, 0] * 111.32 * np.cos(np.deg2rad(lat0)); y = poly[:, 1] * 110.57
    area = 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
    return np.sqrt(area / np.pi)


def detect(h, lat, lon):
    """Return list of (sign, Path, radius_km, amplitude_m) for one day of high-passed SLA."""
    LON, LAT = np.meshgrid(lon, lat)
    filled = np.where(np.isfinite(h), h, 0.0)
    gen = contour_generator(lon, lat, np.where(np.isfinite(h), h, np.nan))
    eddies = []
    for sign in (+1, -1):  # +1 anticyclone (SLA max), -1 cyclone (SLA min)
        g = sign * filled
        ext = (g == maximum_filter(g, size=5)) & np.isfinite(h) & (g > AMIN)
        pts = np.column_stack([LON[ext], LAT[ext]]); vals = g[ext]
        if len(pts) == 0:
            continue
        best = {}
        levels = np.arange(0.0, vals.max(), STEP)
        for lev in levels:
            for line in gen.lines(sign * lev):
                if len(line) < 8 or not np.allclose(line[0], line[-1]):
                    continue  # open contour (hits land / domain edge)
                p = Path(line)
                inside = p.contains_points(pts)
                if inside.sum() != 1:
                    continue  # must enclose exactly one extremum
                i = int(np.flatnonzero(inside)[0]); amp = vals[i] - lev
                r = radius_km(line, line[:, 1].mean())
                if amp < AMIN or not (RMIN <= r <= RMAX):
                    continue
                # levels go outward (lower |SLA|) as lev decreases; keep the largest valid contour
                if i not in best or r > best[i][1]:
                    best[i] = (p, r, amp)
        eddies += [(sign, p, r, amp) for p, r, amp in best.values()]
    return eddies


def main(datadir, year=2024):
    dates, lat, lon, sla = load_sla(glob.glob(f"{datadir}/sla_{year}_*.nc"))
    a = pd.read_csv(f"{datadir}/argo_{year}_kuroshio.csv", skiprows=[1]).drop_duplicates(["platform_number", "cycle_number"])
    deep = pd.read_csv(f"{datadir}/argo_{year}_deep500.csv", skiprows=[1]).drop_duplicates()
    deep_ids = set(zip(deep.platform_number, deep.cycle_number))
    a["time"] = pd.to_datetime(a.time).dt.tz_localize(None); a["day"] = a.time.dt.normalize()
    a["deep"] = [(p, c) in deep_ids for p, c in zip(a.platform_number, a.cycle_number)]
    a["kind"] = "outside"; a["radius"] = np.nan; a["amp"] = np.nan
    day_index = {d: k for k, d in enumerate(dates.normalize())}
    LON, LAT = np.meshgrid(lon, lat); inbox = (LAT >= BOX["lat0"]) & (LAT <= BOX["lat1"]) & (LON >= BOX["lon0"]) & (LON <= BOX["lon1"])
    cover, n_eddies, missing = [], [], 0
    for day, grp in a.groupby("day"):
        k = day_index.get(day)
        if k is None:
            missing += len(grp); a.loc[grp.index, "kind"] = "no_sla"; continue
        h = highpass(sla[k]); ed = detect(h, lat, lon); n_eddies.append(len(ed))
        ocean = inbox & np.isfinite(h); grid_pts = np.column_stack([LON[ocean], LAT[ocean]]); covered = np.zeros(len(grid_pts), bool)
        for _, p, _, _ in ed:
            covered |= p.contains_points(grid_pts)
        cover.append(covered.mean())
        xy = grp[["longitude", "latitude"]].to_numpy()
        for sign, p, r, amp in ed:
            hit = p.contains_points(xy)
            for j in np.flatnonzero(hit):
                idx = grp.index[j]
                if a.at[idx, "kind"] == "outside" or r > a.at[idx, "radius"]:
                    a.at[idx, "kind"] = "anticyclone" if sign > 0 else "cyclone"; a.at[idx, "radius"] = r; a.at[idx, "amp"] = amp
    a.to_csv(f"{datadir}/argo_{year}_eddy_class.csv", index=False)
    print(f"Argo profiles {year} in box: {len(a)} (no SLA map that day: {missing})")
    print(f"Eddies per map: mean {np.mean(n_eddies):.0f}; ocean area inside eddies: {100*np.mean(cover):.0f}%")
    for label, sub in [("all eddies (r>=25 km, amp>=1 cm)", a),
                       ("strong eddies (r>=50 km, amp>=5 cm, as WenHai-E2E)", a.assign(kind=np.where((a.radius >= 50) & (a.amp >= 0.05), a.kind, "outside")))]:
        c = sub.kind.value_counts(); cd = sub[sub.deep].kind.value_counts()
        print(f"\n{label}")
        for k in ["anticyclone", "cyclone", "outside"]:
            print(f"  {k:12s} {c.get(k, 0):5d} profiles   ({cd.get(k, 0)} reach 500 m)")
    sub = a[(a.radius >= 50) & (a.amp >= 0.05)]
    print("\nstrong-eddy profiles per month:", sub.groupby(sub.time.dt.month).size().to_dict())
    print("distinct floats contributing (strong eddies):", sub.platform_number.nunique())


if __name__ == "__main__":
    # self-check: a synthetic Gaussian eddy must be found with the right sign and roughly the right radius
    lat = np.arange(25, 45.01, 0.25); lon = np.arange(130, 170.01, 0.25); LON, LAT = np.meshgrid(lon, lat)
    test = 0.2 * np.exp(-((LON - 150) ** 2 + (LAT - 35) ** 2) / (2 * 0.8 ** 2))
    ed = detect(test, lat, lon)
    assert len(ed) == 1 and ed[0][0] == 1 and 60 < ed[0][2] < 250, ed
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2024)
