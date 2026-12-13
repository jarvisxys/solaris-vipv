"""E10: physical check of the facet irradiance chain (journal revision).

Measured 1-min irradiance on a 40-degree south and three vertical (E, S, W) surfaces at NREL's
Solar Radiation Research Laboratory (Golden, Colorado) is predicted from the measured GHI,
DNI, DHI and albedo with the twin's own Perez chain (series.facet_terms, beam with
circumsolar + isotropic + horizon band + ground). The vertical surfaces stand in for the
85-degree side facets and the 60-degree tailgate, whose loss is the largest step of the E5
waterfall (facet orientation). The north sensor is left out (it faces a building since 2011).

fetch: MIDC raw data, month by month, only the configured columns -> data/raw/srrl/.
run:   quality filter (zenith, component closure, snow days), hourly sums, mean bias error
       (MBE) and root-mean-square error (RMSE) per surface, and the annual ratio of each
       surface to GHI, measured vs modeled.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pvlib
import yaml

from solaris.core.params import REPO_ROOT
from solaris.pv import series

E10_YAML = REPO_ROOT / "configs" / "experiments" / "e10.yaml"
RAW = REPO_ROOT / "data" / "raw" / "srrl"


def config():
    return yaml.safe_load(E10_YAML.read_text(encoding="utf-8"))


def wanted(cfg):
    cols = list(cfg["columns"].values()) + [s[2] for s in cfg["surfaces"].values()]
    return cols + list(cfg["excluded"].values())


def fetch(out_csv):
    from pvlib.iotools import read_midc_raw_data_from_nrel

    cfg = config()
    y = cfg["year"]
    parts = []
    for m in range(1, 13):
        start = pd.Timestamp(year=y, month=m, day=1)
        end = start + pd.offsets.MonthEnd(0)
        d = read_midc_raw_data_from_nrel(cfg["site"]["id"], start, end)
        parts.append(d[wanted(cfg)])
        print(f"[e10] {start:%Y-%m}: {len(d)} rows", flush=True)
    df = pd.concat(parts)
    df.index = df.index.tz_convert(cfg["site"]["tz"])
    Path(out_csv).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_csv, float_format="%.3f")
    return len(df)


def load(path, cfg):
    df = pd.read_csv(path, index_col=0)
    df.index = pd.to_datetime(df.index, utc=True).tz_convert(cfg["site"]["tz"])
    return df


def sun_of(index, cfg):
    """series.facet_terms' sun dict at mid-minute (MIDC stamps the end of each minute)."""
    s = cfg["site"]
    t = index - pd.Timedelta(seconds=30)
    sp = pvlib.solarposition.get_solarposition(t, s["latitude"], s["longitude"], s["altitude"])
    zen = sp["apparent_zenith"].to_numpy()
    return {
        "zen": zen,
        "az": sp["azimuth"].to_numpy(),
        "el": sp["apparent_elevation"].to_numpy(),
        "extra": pvlib.irradiance.get_extra_radiation(t).to_numpy(),
        "am": np.asarray(pvlib.atmosphere.get_relative_airmass(zen), float),
    }


def snow_days(df, sun, cfg):
    """Per minute: True on a snow day. The day's median albedo or snow depth over the minutes
    with the sun above snow_day_max_zenith_deg decides (MIDC sentinels -7999/-99999 and night
    albedo values are dropped)."""
    c, q = cfg["columns"], cfg["quality"]
    hi = sun["zen"] < q["snow_day_max_zenith_deg"]
    alb = df[c["albedo"]].where(df[c["albedo"]].between(0, 1))[hi]
    snow = df[c["snow"]].where(df[c["snow"]] > -100)[hi]
    day_hi = df.index.normalize()[hi]
    bad = (alb.groupby(day_hi).median() > q["snow_albedo"]) | (
        snow.groupby(day_hi).median() > q["snow_depth_cm"]
    )
    return bad.reindex(df.index.normalize()).fillna(True).to_numpy(bool)


def valid_minutes(df, sun, cfg):
    """Daylight minutes with consistent components, on days without snow."""
    c, q = cfg["columns"], cfg["quality"]
    ghi, dni, dhi = (df[c[k]].to_numpy(float) for k in ("ghi", "dni", "dhi"))
    zen = sun["zen"]
    comp = dni * np.cos(np.radians(zen)) + dhi
    ok = (zen < q["max_zenith_deg"]) & (ghi > q["min_ghi"]) & (dni >= 0) & (dhi > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        ok &= np.abs(ghi - comp) <= q["closure_tol"] * ghi
    ok &= ~snow_days(df, sun, cfg)
    for s in cfg["surfaces"].values():
        ok &= np.isfinite(df[s[2]].to_numpy(float)) & (df[s[2]].to_numpy(float) > -5)
    return ok


def modeled(df, sun, cfg):
    c = cfg["columns"]
    w = {k: df[c[k]].to_numpy(float).clip(min=0) for k in ("ghi", "dni", "dhi")}
    alb = df[c["albedo"]].to_numpy(float)
    alb = np.where((alb >= 0) & (alb <= 1), alb, 0.2).clip(0.05, 0.4)
    out = {}
    for name, (tilt, az, _) in cfg["surfaces"].items():
        b, i, h, g, _ = series.facet_terms(float(tilt), float(az), sun, w, alb)
        out[name] = b + i + h + g
    return out


def metrics(meas_h, mod_h):
    d = mod_h - meas_h
    m = meas_h.mean()
    return {
        "n_hours": int(len(meas_h)),
        "mbe_pct": float(100 * d.mean() / m),
        "rmse_pct": float(100 * np.sqrt((d**2).mean()) / m),
        "r": float(np.corrcoef(meas_h, mod_h)[0, 1]),
    }


def run(raw_csv, out_table, out_summary):
    cfg = config()
    df = load(raw_csv, cfg)
    sun = sun_of(df.index, cfg)
    ok = valid_minutes(df, sun, cfg)
    mod = modeled(df, sun, cfg)
    hour = df.index.floor("h")
    rows = {"ghi": df[cfg["columns"]["ghi"]].to_numpy(float)}
    for name, (_, _, col) in cfg["surfaces"].items():
        rows[f"meas_{name}"] = df[col].to_numpy(float)
        rows[f"mod_{name}"] = mod[name]
    m = pd.DataFrame(rows, index=df.index)[ok]
    n = m.groupby(hour[ok]).size()
    h = m.groupby(hour[ok]).mean()[n >= cfg["quality"]["min_valid_minutes"]]
    summary = {
        "site": cfg["site"]["id"],
        "year": cfg["year"],
        "minutes_valid": int(ok.sum()),
        "hours": int(len(h)),
        "surfaces": {},
    }
    for name in cfg["surfaces"]:
        meas, md = h[f"meas_{name}"].to_numpy(), h[f"mod_{name}"].to_numpy()
        summary["surfaces"][name] = {
            **metrics(meas, md),
            "ratio_to_ghi_meas": float(meas.sum() / h["ghi"].sum()),
            "ratio_to_ghi_mod": float(md.sum() / h["ghi"].sum()),
        }
    vert = [k for k in cfg["surfaces"] if k.startswith("V-")]
    meas_v = sum(h[f"meas_{k}"] for k in vert) / len(vert)
    mod_v = sum(h[f"mod_{k}"] for k in vert) / len(vert)
    summary["vertical_mean"] = {
        **metrics(meas_v.to_numpy(), mod_v.to_numpy()),
        "ratio_to_ghi_meas": float(meas_v.sum() / h["ghi"].sum()),
        "ratio_to_ghi_mod": float(mod_v.sum() / h["ghi"].sum()),
    }
    Path(out_table).parent.mkdir(parents=True, exist_ok=True)
    h.round(2).rename_axis("hour").to_csv(out_table, lineterminator="\n")
    Path(out_summary).write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["fetch", "run"])
    ap.add_argument("--raw", default=str(RAW / "bms_2023.csv.gz"))
    ap.add_argument("--table", default=str(REPO_ROOT / "results" / "e10" / "table_e10_hourly.csv"))
    ap.add_argument("--summary", default=str(REPO_ROOT / "results" / "e10" / "summary_e10.json"))
    a = ap.parse_args()
    if a.stage == "fetch":
        print(fetch(a.raw))
    else:
        print(json.dumps(run(a.raw, a.table, a.summary), indent=2))
