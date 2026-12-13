"""E12: spread of the parking factor F_park between stalls of one kind (review, 2026-12).

Each parking setting of Table II is one stall chosen by a fixed rule near a seed
(src/solaris/trajectory/parking.py). E12 draws further stalls that meet the same rule:
P1, open ground with no canopy within 20 m and SVF >= 0.95; P2, the Central Avenue curb
with SVF <= 0.5; P3, open ground with a canopy within 5 m and a building within 15 m.
P5 is the shade roof over every P1 stall. The reference stall is always stall 0. For each
stall, F_park is computed with the E4 arithmetic (5-min daylight steps, four headings
averaged, tau as the E4 base), and the reference stall must reproduce E4.

The spread is carried to f_ss through the composition F_sh = sum_k w_k F_k (Eq. 11) of E9:
each parked state's factor is scaled by (F_q / F_ref) of its setting at quantile q, and f_ss
by F_sh' / F_sh (no curtailment: all archetypes stay below f_ss = 1).

Outputs: results/e12/table_e12.csv, results/e12/summary_e12.json.
"""

import argparse
import importlib.util
import json
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely
import yaml
from scipy import ndimage

from solaris.core.params import REPO_ROOT
from solaris.geometry.crs import H_CRS, to_utm
from solaris.shading import bitmask
from solaris.shading.city import RES, D, ground, horizons, read_window
from solaris.site import site_config
from solaris.trajectory import parking as pk
from solaris.trajectory.routes import street_name
from solaris.vehicle import facets, samples, to_world, vehicle_config
from solaris.weather import tmy_hourly

E12_YAML = REPO_ROOT / "configs" / "experiments" / "e12.yaml"
E4_YAML = REPO_ROOT / "configs" / "experiments" / "e4.yaml"
E4_TABLE = REPO_ROOT / "results" / "e4" / "table_e4.csv"
E9_FINE = REPO_ROOT / "results" / "e9" / "summary_e9_fine.json"
E5_TABLE = REPO_ROOT / "results" / "e5" / "table_e5.csv"
ARTERIALS = REPO_ROOT / "data" / "raw" / "osm" / "arterials.gpkg"
ARCH_PARK = {"A1": ("P1", "P3"), "A2": ("P2", "P3"), "A3": ("P5", "P3"), "A4": ("P2", "P1")}


def log(msg):
    print(f"[e12 {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def e4_module():
    spec = importlib.util.spec_from_file_location(
        "e4_parking_run", REPO_ROOT / "experiments" / "e4_parking" / "run.py"
    )
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# ---------------------------------------------------------------- sampling (pure)
def spaced_sample(x, y, n, min_sep, rng, first=None):
    """Indices of up to ``n`` points in random order, each at least ``min_sep`` from those
    already taken; ``first`` (x, y) is taken before any of them."""
    taken = [] if first is None else [first]
    out = []
    for i in rng.permutation(len(x)):
        if len(out) + (first is not None) >= n:
            break
        if all(np.hypot(x[i] - px, y[i] - py) >= min_sep for px, py in taken):
            taken.append((x[i], y[i]))
            out.append(int(i))
    return out


def quantile_fss(fss, comp, park_sites, f_by_setting, q):
    """f_ss with each parked state scaled to quantile ``q`` of its setting (Eq. 11)."""
    st = comp["states"]
    f_sh = comp["F_sh"]
    new = f_sh
    for s in park_sites:
        k = f"park:{s}"
        if k not in st or st[k]["w"] == 0:
            continue
        f = np.asarray(f_by_setting[s], float)
        ratio = np.quantile(f, q) / f[0]
        new += st[k]["w"] * st[k]["F"] * (ratio - 1.0)
    return fss * new / f_sh


# ---------------------------------------------------------------- candidates (same rules)
def candidates_p1(seed, pc, sc, eye, n_screen, rng):
    x0, y0 = seed
    x, y = pk.grid_around(x0, y0, pc["search_radius_m"], pc["grid_m"])
    cls, cdsm, tr = pk._layers(x0, y0, pc["search_radius_m"])
    far = ndimage.distance_transform_edt(cdsm <= 0) * RES
    ok = (pk._at(cls, tr, x, y) == pk.GROUND) & (pk._at(far, tr, x, y) >= pc["P1"]["canopy_free_m"])
    x, y = x[ok], y[ok]
    i = rng.permutation(len(x))[:n_screen]
    x, y = x[i], y[i]
    svf = pk.svf_at(x, y, ground(x, y) + eye, sc)
    k = svf >= pc["P1"]["svf_min"]
    return x[k], y[k], svf[k]


def candidates_p2(pc, sc, eye):
    p = pc["P2"]
    edges = gpd.read_file(ARTERIALS).to_crs(H_CRS)
    e = edges[edges["name"].map(street_name) == p["street"]]
    lat0, lat1 = p["lat_range"]
    (_, y0), (_, y1) = to_utm(lat0, -112.074), to_utm(lat1, -112.074)
    rows = []
    for gm in e.geometry:
        d = np.arange(1.0, gm.length - 1.0, pc["grid_m"])
        if len(d) == 0:
            continue
        pts = shapely.line_interpolate_point(gm, d)
        nxt = shapely.line_interpolate_point(gm, d + 1.0)
        px, py = shapely.get_x(pts), shapely.get_y(pts)
        nx, ny = shapely.get_y(nxt) - py, -(shapely.get_x(nxt) - px)
        flip = np.where(nx < 0, -1.0, 1.0)
        nrm = np.hypot(nx, ny) + 1e-9
        ex, ey = flip * nx / nrm, flip * ny / nrm
        for off in p["curb_offsets_m"]:
            rows.append(pd.DataFrame({"x": px + off * ex, "y": py + off * ey}))
            rows.append(pd.DataFrame({"x": px - off * ex, "y": py - off * ey}))
    c = pd.concat(rows, ignore_index=True)
    c = c[(c["y"] >= y0) & (c["y"] <= y1)].drop_duplicates(subset=["x", "y"])
    x_axis, _ = to_utm(sum(p["lat_range"]) / 2, p["axis_lon"])
    c = c[np.abs(c["x"] - x_axis) <= p["axis_tolerance_m"]]
    cx, cy = c["x"].to_numpy(), c["y"].to_numpy()
    b = (cx.min() - 5, cy.min() - 5, cx.max() + 5, cy.max() + 5)
    cls, tr = read_window(D / "classes.tif", b)
    cdsm, _ = read_window(D / "cdsm.tif", b)
    holes, _ = read_window(D / "dsm_holes.tif", b)
    to_bld = ndimage.distance_transform_edt(cls != pk.BUILDING) * RES
    ok = (pk._at(cls, tr, cx, cy) == pk.GROUND) & (pk._at(np.nan_to_num(cdsm), tr, cx, cy) <= 0)
    ok &= (pk._at(holes, tr, cx, cy) == 0) & (
        pk._at(to_bld, tr, cx, cy) >= p["min_wall_distance_m"]
    )
    cx, cy = cx[ok], cy[ok]
    svf = pk.svf_at(cx, cy, ground(cx, cy) + eye, sc)
    k = svf <= p["svf_max"]
    return cx[k], cy[k], svf[k]


def candidates_p3(seed, pc):
    x0, y0 = seed
    x, y = pk.grid_around(x0, y0, pc["search_radius_m"], pc["grid_m"])
    cls, cdsm, tr = pk._layers(x0, y0, pc["search_radius_m"])
    to_canopy = ndimage.distance_transform_edt(cdsm <= 0) * RES
    to_bld = ndimage.distance_transform_edt(cls != pk.BUILDING) * RES
    ok = (
        (pk._at(cls, tr, x, y) == pk.GROUND)
        & (pk._at(cdsm, tr, x, y) <= 0)
        & (pk._at(to_canopy, tr, x, y) <= pc["P3"]["canopy_within_m"])
        & (pk._at(to_bld, tr, x, y) <= pc["P3"]["building_within_m"])
    )
    return x[ok], y[ok], np.full(ok.sum(), np.nan)


# ---------------------------------------------------------------- energy (E4 arithmetic)
def masks(site, heading, vcfg, cfg, e4m):
    """E4 site_masks without writing mask files (ground stalls only: no deck)."""
    s = samples(facets(vcfg), vcfg["sample_spacing_m"])
    x0, y0 = site["x"], site["y"]
    zg = float(ground([x0], [y0])[0])
    world = to_world(s[["x_body", "y_body", "z_body"]].to_numpy(), x0, y0, zg, heading)
    h_b, h_a = horizons(world[:, 0], world[:, 1], world[:, 2], cfg["shading"])
    mb, ma = bitmask(h_b, e4m.EL_STEP), bitmask(h_a, e4m.EL_STEP)
    if site.get("canopy"):
        c = e4m.canopy_mask(world, x0, y0, zg, heading, cfg["parking"]["P5"])
        mb, ma = mb | c, ma | c
    return mb, ma, world


def main(out_table, out_summary):
    e12 = yaml.safe_load(E12_YAML.read_text(encoding="utf-8"))
    e4 = yaml.safe_load(E4_YAML.read_text(encoding="utf-8"))
    cfg, vcfg = site_config(), vehicle_config()
    pc, sc, eye = cfg["parking"], cfg["shading"], cfg["routes"]["eye_height_m"]
    e4m = e4_module()
    ref = e4m.load_sites()
    rng = np.random.default_rng(e12["seed"])
    n, sep = e12["n_stalls"], e12["min_separation_m"]
    seeds = {k: to_utm(*cfg["aoi"]["seeds"][k][0]) for k in ("P1", "P3")}

    stalls = {}
    for s, (cx, cy, csvf) in (
        ("P1", candidates_p1(seeds["P1"], pc, sc, eye, e12["svf_screen"], rng)),
        ("P2", candidates_p2(pc, sc, eye)),
        ("P3", candidates_p3(seeds["P3"], pc)),
    ):
        r0 = ref[s]
        idx = spaced_sample(cx, cy, n, sep, rng, first=(r0["x"], r0["y"]))
        stalls[s] = [{"x": r0["x"], "y": r0["y"], "svf": r0["svf"], "reference": True}] + [
            {"x": cx[i], "y": cy[i], "svf": csvf[i], "reference": False} for i in idx
        ]
        log(f"{s}: {len(cx)} candidates, {len(stalls[s])} stalls")

    wx, meta = tmy_hourly()
    t, sp = e4m.time_steps(e12["step_min"], meta["latitude"], meta["longitude"], meta["altitude"])
    keep = ((t.dayofyear - 1) % e12["day_stride"]) == 0
    t, sp = t[keep], sp[keep]
    hour = (t.dayofyear - 1) * 24 + t.hour
    wx_steps = wx.iloc[hour].set_index(t)
    dt_h = e12["step_min"] / 60.0
    tau = e4["tree_transmissivity"]
    e4cfg = dict(e4, step_min=e12["step_min"])

    rows = []
    # P5 is the P1 stall under the roof: it reuses the P1 masks of the same heading
    with_roof = "P5" in e12["settings"]
    for s in [x for x in e12["settings"] if x != "P5"]:
        for j, st in enumerate(stalls[s]):
            zg = float(ground([st["x"]], [st["y"]])[0])
            fh = {s: {}, "P5": {}}
            for hname, hdeg in e4["headings_deg"].items():
                mb, ma, world = masks(st, hdeg, vcfg, cfg, e4m)
                variants = [(s, mb, ma)]
                if s == "P1" and with_roof:
                    c = e4m.canopy_mask(world, st["x"], st["y"], zg, hdeg, pc["P5"])
                    variants.append(("P5", mb | c, ma | c))
                for v, vb, va in variants:
                    sid = f"{v}-{j:02d}"
                    es, eo = e4m.site_energy(
                        {"id": sid},
                        hdeg,
                        e4cfg,
                        vcfg,
                        wx_steps,
                        sp,
                        dt_h,
                        cfg,
                        tau,
                        {(sid, hdeg): (vb, va, world)},
                    )
                    fh[v][hname] = es.sum() / eo.sum()
            for v, d in fh.items():
                if not d:
                    continue
                rows.append(
                    {
                        "setting": v,
                        "stall": j,
                        "reference": st["reference"],
                        "x": st["x"],
                        "y": st["y"],
                        "svf": st["svf"],
                        "F_park": float(np.mean(list(d.values()))),
                        **{f"F_park_{h}": x for h, x in d.items()},
                    }
                )
                log(f"{v}-{j:02d}: F_park {rows[-1]['F_park']:.4f}")
    t12 = pd.DataFrame(rows)

    e4t = pd.read_csv(E4_TABLE)
    e4t = e4t[(e4t.month == "year") & (e4t.tau == e4["tree_transmissivity"])]
    e4s = e4t.groupby("site")["F_park"].mean().to_dict()  # 6 significant digits
    fine = json.loads(E9_FINE.read_text(encoding="utf-8"))
    e5 = pd.read_csv(E5_TABLE)
    e5 = e5[(e5.weather == "tmy") & (e5.step == "mismatch")].set_index("archetype")
    exact = e12["step_min"] == e4["step_min"] and e12["day_stride"] == 1
    f_by = {s: g.sort_values("stall")["F_park"].to_list() for s, g in t12.groupby("setting")}
    summary = {"n_stalls": n, "min_separation_m": sep, "settings": {}, "archetypes": {}}
    for s, f in f_by.items():
        err = abs(f[0] - e4s[s]) / e4s[s]
        if exact:
            assert err <= e12["closure_tol"], f"{s}: reference {f[0]} vs E4 {e4s[s]}"
        fa = np.asarray(f)
        summary["settings"][s] = {
            "n": len(f),
            "F_ref": f[0],
            "F_ref_e4": e4s[s],
            "ref_rel_err": err,
            "min": fa.min(),
            "max": fa.max(),
            **{f"q{int(q * 100)}": float(np.quantile(fa, q)) for q in e12["quantiles"]},
            "ref_rank": int((fa < f[0]).sum()),
        }
    for a, sites in ARCH_PARK.items():
        fss = float(e5.loc[a, "fss"])
        summary["archetypes"][a] = {
            "fss_final": fss,
            **{
                f"fss_q{int(q * 100)}": quantile_fss(fss, fine["composition"][a], sites, f_by, q)
                for q in e12["quantiles"]
            },
        }
    for p in (out_table, out_summary):
        Path(p).parent.mkdir(parents=True, exist_ok=True)
    t12.to_csv(out_table, index=False, lineterminator="\n", float_format="%.6g")
    Path(out_summary).write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", default="results/e12/table_e12.csv")
    ap.add_argument("--summary", default="results/e12/summary_e12.json")
    a = ap.parse_args()
    print(json.dumps(main(a.table, a.summary), indent=2))
