"""S2: download full Argo T/S profiles for the POC window, apply QC, convert to potential temperature,
interpolate to common depths.  Output: data/poc/argo_profiles.npz  (meta table + T, S on DEPTHS)

  python scripts/poc/s2_argo_profiles.py data/poc 2024-01-04 2024-04-06
"""
import io, os, sys
import numpy as np, pandas as pd, requests, gsw
sys.path.insert(0, os.path.dirname(__file__))
from common import BOX, DEPTHS, to_depths

URL = "https://erddap.ifremer.fr/erddap/tabledap/ArgoFloats.csv"
COLS = ("platform_number,cycle_number,time,latitude,longitude,data_mode,position_qc,time_qc,"
        "pres,pres_qc,pres_adjusted,pres_adjusted_qc,temp,temp_qc,temp_adjusted,temp_adjusted_qc,"
        "psal,psal_qc,psal_adjusted,psal_adjusted_qc")
GOOD = {"1", "2"}


def fetch(t0, t1, raw):
    if not os.path.exists(raw):
        b = BOX
        q = (f"{URL}?{COLS}&latitude>={b['lat0']}&latitude<={b['lat1']}&longitude>={b['lon0']}&longitude<={b['lon1']}"
             f"&time>={t0}T00:00:00Z&time<{t1}T00:00:00Z&pres<=600")
        r = requests.get(q, timeout=1800)
        r.raise_for_status()
        open(raw, "w").write(r.text)
    return pd.read_csv(raw, skiprows=[1], dtype=str)


def pick(df, name):
    """Adjusted value and flag in A/D mode, raw value and flag in R mode."""
    adj = df.data_mode.str.strip().isin(["A", "D"])
    val = np.where(adj, df[f"{name}_adjusted"], df[name]).astype(float)
    qc = np.where(adj, df[f"{name}_adjusted_qc"], df[f"{name}_qc"]).astype(str)
    qc = pd.Series(qc).str.replace(r"\.0$", "", regex=True).str.strip().values
    return val, np.isin(qc, list(GOOD))


def main(out, t0, t1):
    os.makedirs(out, exist_ok=True)
    df = fetch(t0, t1, f"{out}/argo_raw.csv")
    for c in ["pres", "pres_adjusted", "temp", "temp_adjusted", "psal", "psal_adjusted", "latitude", "longitude"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    p, pok = pick(df, "pres"); t, tok = pick(df, "temp"); s, sok = pick(df, "psal")
    df["p"], df["t"], df["s"] = p, np.where(pok & tok, t, np.nan), np.where(pok & sok, s, np.nan)
    df.loc[~pok, "p"] = np.nan
    meta, T, S = [], [], []
    for (pf, cy), g in df.groupby(["platform_number", "cycle_number"]):
        r0 = g.iloc[0]
        if str(r0.position_qc).strip() not in GOOD or str(r0.time_qc).strip() not in GOOD:
            continue
        lat, lon = float(r0.latitude), float(r0.longitude)
        z = -gsw.z_from_p(g.p.values, lat)
        sp = np.where(np.isfinite(g.s.values), g.s.values, 34.5)  # shortcut: S only enters the t->theta conversion (<0.01 C effect)
        sa = gsw.SA_from_SP(sp, g.p.values, lon, lat)
        theta = gsw.pt0_from_t(sa, g.t.values, g.p.values)  # forecasts carry potential temperature
        Tz, Sz = to_depths(z, theta), to_depths(z, g.s.values)
        if np.isfinite(Tz).sum() < 10:
            continue
        meta.append(dict(platform_number=int(pf), cycle_number=int(cy), time=r0.time, latitude=lat, longitude=lon,
                         data_mode=str(r0.data_mode).strip()))
        T.append(Tz); S.append(Sz)
    meta = pd.DataFrame(meta)
    np.savez_compressed(f"{out}/argo_profiles.npz", meta=meta.to_records(index=False), T=np.array(T), S=np.array(S), depths=DEPTHS)
    reach = np.isfinite(np.array(T)[:, -1]).mean()
    print(f"profiles kept {len(meta)} | reach 500 m: {100 * reach:.0f}% | raw rows {len(df)}")


if __name__ == "__main__":
    main(*sys.argv[1:4])
