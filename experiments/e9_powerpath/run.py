"""E9: PV power path and charging architecture (journal revision).

Stage 1, ``fine``: the E5 final step (buildings, trees at tau, electrical mismatch) per facet
at 5-min steps for archetypes A1-A4 on the TMY. Driving is computed per second with the E3/E5
arithmetic and binned to 5 min; parking per 5-min step and per heading (E4 masks). The sum
over facets and headings reproduces E5's final-step harvest (closure 1e-6). The same pass
writes the E11 sensitivity cases (tree transmissivity, hot skin, single parking headings)
and the per-state energies behind the shading-factor composition F_sh = sum_k w_k F_k.

Stage 2, ``powerpath``: per-facet MPPT part-load losses and the parked charging architectures
of src/solaris/powerpath.py, swept over the HV wake-up load, through the conference SoC
loop (core.simulate, pv_kwh=). The ideal path (no part-load, no wake-up) reproduces E5.

Outputs: data/derived/e9/fine.npz (not committed), results/e9/summary_e9_fine.json,
results/e9/table_e9.csv, summary_e9.json, fig_e9_powerpath.png/.pdf.
"""

import argparse
import importlib.util
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from solaris import annual, core
from solaris import powerpath as pp
from solaris.core.params import REPO_ROOT
from solaris.pv import electrical as el
from solaris.pv import series
from solaris.pv.model import cell_temperature, pv_energy
from solaris.shading import parked
from solaris.site import site_config
from solaris.trajectory import schedules as sch
from solaris.vehicle import facets, vehicle_config

E9_YAML = REPO_ROOT / "configs" / "experiments" / "e9.yaml"
E3_YAML = REPO_ROOT / "configs" / "experiments" / "e3.yaml"
E4_YAML = REPO_ROOT / "configs" / "experiments" / "e4.yaml"
FIT = REPO_ROOT / "results" / "e6" / "fit_fmm.json"
E5_TABLE = REPO_ROOT / "results" / "e5" / "table_e5.csv"
E5_HOURLY = REPO_ROOT / "results" / "e5" / "table_e5_hourly.csv.gz"
SITE = "Phoenix"
HEADING_DEG = {"N": 0, "E": 90, "S": 180, "W": 270}
N_STEPS = 365 * 288
STEP_S = 300


def log(msg):
    print(f"[e9 {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _module(name, rel):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def e3_module():
    return _module("e3_driving_run", "experiments/e3_driving/run.py")


def e5_module():
    return _module("e5_annual_run", "experiments/e5_annual/run.py")


def faiman_coeffs(vcfg, variant=None):
    fa = vcfg["pv"]["faiman"] if variant is None else vcfg["pv"]["faiman_sensitivity"][variant]
    return fa["u0"], fa["u1"]


def cases_of(e9, vcfg):
    """Stage-1 cases: (kind, tau, Faiman driving, Faiman parked)."""
    tau = e9["tree_transmissivity"]
    base = faiman_coeffs(vcfg)
    hot = e9["sensitivity"]["hot"]
    c = {
        "open": ("open", tau, base, base),
        "shaded": ("C", tau, base, base),
        "final": ("Cmm", tau, base, base),
        "hot": (
            "Cmm",
            tau,
            faiman_coeffs(vcfg, hot["driving"]),
            faiman_coeffs(vcfg, hot["parked"]),
        ),
    }
    for t in e9["sensitivity"]["tau"]:
        c[f"tau{t:g}"] = ("Cmm", t, base, base)
    return c


def _bin5(t_s, e):
    return np.bincount((t_s // STEP_S).astype(np.int64), weights=e, minlength=N_STEPS)


# ---------------------------------------------------------------- driving, 1 s -> 5 min
def drive_segment(seg, f, hz, e3m, e3, cfg, vcfg, W, meta, days, fit, cases):
    """Per case, per-facet driving energy (kWh) binned to the 5-min steps of the year."""
    geo = e3m.TripGeometry(f, hz, e3, cfg, vcfg)
    n = len(f)
    t_s = (days[:, None] * 86400 + f["clock_s"].to_numpy()[None, :]).ravel()
    sun = series.sun_at(t_s, meta)
    nd = len(days)
    # per facet and second: share of samples behind a building, and behind trees only
    fb = {fc.id: np.zeros((nd, n)) for fc in geo.fs}
    ft = {fc.id: np.zeros((nd, n)) for fc in geo.fs}
    az, elv = sun["az"].reshape(nd, n), sun["el"].reshape(nd, n)
    for i in range(nd):
        if not (elv[i] > 0).any():
            continue
        bld, tree = geo.beam(az[i], elv[i])
        for fc in geo.fs:
            k = geo.sid == fc.id
            fb[fc.id][i] = bld[:, k].mean(axis=1)
            ft[fc.id][i] = (tree[:, k] & ~bld[:, k]).mean(axis=1)
    cov = np.tile(geo.cov, nd)
    heading = np.tile(geo.heading, nd)
    w = W.at(t_s)
    T, wind = w["temp_air"], w["wind_speed"] + np.tile(f["speed"].to_numpy(), nd)
    albedo = vcfg["pv"]["albedo"]
    out = {c: np.zeros((len(geo.fs), N_STEPS)) for c in cases}
    for j, fc in enumerate(geo.fs):
        caz = (heading + fc.azimuth_body_deg) % 360
        beam, iso, hzc, ground, sunny = series.facet_terms(fc.tilt_deg, caz, sun, w, albedo)
        v = {k: np.tile(a, nd) for k, a in geo.views[fc.id].items()}
        ground_c = np.where(cov, 0.0, ground)
        b_, t_ = fb[fc.id].ravel(), ft[fc.id].ravel()
        for c, (kind, tau, (u0, u1), _) in cases.items():
            if kind == "open":
                g = beam + iso + hzc + ground
                s = None
            else:
                vb = np.where(cov, 0.0, 1.0 - b_ - (1.0 - tau) * t_)
                svf = v["svf_a"] + tau * (v["svf_b"] - v["svf_a"])
                hz_ = v["hz_a"] + tau * (v["hz_b"] - v["hz_a"])
                g = vb * beam + np.where(cov, 0, svf) * iso + np.where(cov, 0, hz_) * hzc + ground_c
                s = np.where(sunny & (beam > 0), 1.0 - vb, 0.0)
            e = pv_energy(fc.area_m2, g, cell_temperature(g, T, wind, "faiman", u0, u1)) / 3600.0
            if kind == "Cmm":
                e = e * el.fmm(s, **fit)
            out[c][j] = _bin5(t_s, e)
    del geo
    return out


# ---------------------------------------------------------------- parked, 5 min
def park_site(site, headings, vcfg, W, meta, band_deg, fit, keep, cases):
    """Per case, per heading, per-facet parked energy (kWh) of every 5-min step."""
    t_s = np.arange(N_STEPS) * STEP_S
    sun = series.sun_at(t_s, meta, offset_s=STEP_S / 2)
    day = (sun["el"] > 0) & keep
    sun_d = {k: a[day] for k, a in sun.items()}
    w = W.at(t_s[day] + STEP_S / 2)
    T, wind = w["temp_air"], w["wind_speed"]
    albedo = vcfg["pv"]["albedo"]
    dt_h = STEP_S / 3600.0
    fs = facets(vcfg)
    out = {c: np.zeros((len(headings), len(fs), N_STEPS)) for c in cases}
    for hi, hname in enumerate(headings):
        hdeg = HEADING_DEG[hname]
        mb, ma = parked.load_masks(site, hdeg)
        views = {
            t: parked.facet_views(mb, ma, vcfg, hdeg, t, band_deg)
            for t in {c[1] for c in cases.values()}
        }
        for j, fc in enumerate(fs):
            caz = (hdeg + fc.azimuth_body_deg) % 360
            beam, iso, hzc, ground, sunny = series.facet_terms(fc.tilt_deg, caz, sun_d, w, albedo)
            idx = views[next(iter(views))][fc.id]["idx"]
            vbs = {}
            for c, (kind, tau, _, (u0, u1)) in cases.items():
                if kind == "open":
                    g = beam + iso + hzc + ground
                else:
                    if tau not in vbs:
                        vbs[tau] = parked.sample_vb(
                            mb, ma, idx, sun_d["az"], sun_d["el"], tau
                        ).mean(axis=1)
                    vb, vw = vbs[tau], views[tau][fc.id]
                    g = vb * beam + vw["svf"] * iso + vw["vhz"] * hzc + ground
                e = pv_energy(fc.area_m2, g, cell_temperature(g, T, wind, "faiman", u0, u1)) * dt_h
                if kind == "Cmm":
                    e = e * el.fmm(np.where(sunny & (beam > 0), 1.0 - vb, 0.0), **fit)
                out[c][hi, j, day] = e
    return out


def composition(states):
    """F_sh = sum_k w_k F_k over states k (driving routes, parking sites) from their open-sky
    and shaded energies {k: (E_open, E_shaded)}: w_k = E_open,k / sum E_open, F_k = shaded/open.
    Exact by construction: it equals sum E_shaded / sum E_open."""
    e_open = sum(o for o, _ in states.values())
    st = {k: {"w": o / e_open, "F": s / o if o > 0 else 1.0} for k, (o, s) in states.items()}
    return {"F_sh": sum(v["w"] * v["F"] for v in st.values()), "states": st}


def fine(out_npz, out_summary, day_stride=None):
    e9 = yaml.safe_load(E9_YAML.read_text(encoding="utf-8"))
    e3 = yaml.safe_load(E3_YAML.read_text(encoding="utf-8"))
    e4 = yaml.safe_load(E4_YAML.read_text(encoding="utf-8"))
    scfg = sch.schedules_config()
    cfg, vcfg = site_config(), vehicle_config()
    fit_all = json.loads(FIT.read_text(encoding="utf-8"))
    fit = {k: fit_all[k] for k in ("k", "alpha", "beta")}
    stride = day_stride or e9["day_stride"]
    days = np.arange(0, 365, stride)
    keep = np.zeros(N_STEPS, bool)
    for d in days:
        keep[d * 288 : (d + 1) * 288] = True
    W, meta = series.load_weather(e9["weather"])
    cases = cases_of(e9, vcfg)
    archs = e9["archetypes"]
    e3m, e5m = e3_module(), e5_module()
    nf = len(facets(vcfg))

    segs = sorted({s for a in archs for s in sch.segments(a)}, key=lambda s: (s.start_s, s.route))
    frames = e5m.segment_frames(segs, e3m, scfg["demand_seed"])
    hz = e3m.position_horizons(frames, cfg, e3["position_round_m"])
    log(f"{len(segs)} driving segments, {len(days)} days, cases {list(cases)}")
    drive = {a: {c: np.zeros((nf, N_STEPS)) for c in cases} for a in archs}
    route_e = {a: {} for a in archs}  # archetype -> route -> {case: kWh}
    for i, seg in enumerate(segs):
        t0 = time.time()
        d = drive_segment(seg, frames[seg], hz[seg], e3m, e3, cfg, vcfg, W, meta, days, fit, cases)
        for a in archs:
            if seg in sch.segments(a):
                r = route_e[a].setdefault(seg.route, {c: 0.0 for c in cases})
                for c in cases:
                    drive[a][c] += d[c]
                    r[c] += float(d[c].sum())
        log(
            f"segment {i + 1}/{len(segs)} {seg.route} @{seg.start_s / 3600:.2f} h: "
            f"{time.time() - t0:.0f} s"
        )

    sites = sorted({s for a in archs for s in sch.sites_used(a)})
    park = {}
    for site in sites:
        t0 = time.time()
        park[site] = park_site(
            site, scfg["headings"][site], vcfg, W, meta, e4["horizon_band_deg"], fit, keep, cases
        )
        log(f"parked {site}: {time.time() - t0:.0f} s")

    # reference: E5's hourly final-step series (8760 values; table_e5.csv keeps 6 digits only)
    e5h = pd.read_csv(E5_HOURLY)
    arrays, summary = {}, {"days": int(len(days)), "closure": {}, "composition": {}}
    n_scen = max(len(h) for h in scfg["headings"].values())
    for a in archs:
        site_arr, frac = e5m.archetype_parking(a, days, e9["step_min"])
        park_a = {c: np.zeros((n_scen, nf, N_STEPS)) for c in cases}
        site_open, site_shaded = {}, {}
        for site in set(site_arr[frac > 0]):
            m = site_arr == site
            for c in cases:
                hs = park[site][c]
                for j in range(n_scen):  # scenario j parks at heading j mod n at every site
                    park_a[c][j][:, m] += frac[m] * hs[j % len(hs)][:, m]
            mean = {c: park[site][c].mean(axis=0)[:, m] for c in ("open", "shaded")}
            site_open[site] = float((frac[m] * mean["open"]).sum())
            site_shaded[site] = float((frac[m] * mean["shaded"]).sum())
        # heading-averaged totals per case (what E5 integrates)
        tot = {c: drive[a][c].sum() + park_a[c].mean(axis=0).sum() for c in cases}
        ref_h = e5h[f"{a}|mismatch|pv_kWh"].to_numpy()
        ref = float(ref_h.sum())
        rel = annual.rel(tot["final"], ref)
        fine_h = drive[a]["final"].sum(axis=0) + park_a["final"].mean(axis=0).sum(axis=0)
        hour_err = float(np.max(np.abs(fine_h.reshape(-1, 12).sum(axis=1) - ref_h)))
        if stride == 1:
            assert rel <= e9["closure_tol"], f"{a}: fine {tot['final']:.6f} vs E5 {ref:.6f}"
        summary["closure"][a] = {
            "fine_kWh": tot["final"],
            "e5_kWh": ref,
            "rel": rel,
            "max_hour_abs_kWh": hour_err,
        }
        # composition F_sh = sum_k w_k F_k over driving routes and parking sites
        states = {
            **{f"drive:{r}": (v["open"], v["shaded"]) for r, v in route_e[a].items()},
            **{f"park:{s}": (site_open[s], site_shaded[s]) for s in site_open},
        }
        summary["composition"][a] = composition(states)
        arrays[f"{a}_drive"] = drive[a]["final"]
        for j in range(n_scen):
            arrays[f"{a}_park_s{j}"] = park_a["final"][j]
        for c in cases:  # hourly totals over facets, heading-averaged, for E11
            fine5 = drive[a][c].sum(axis=0) + park_a[c].mean(axis=0).sum(axis=0)
            arrays[f"{a}_hourly_{c}"] = fine5.reshape(-1, 12).sum(axis=1)
        for j in range(n_scen):
            fine5 = drive[a]["final"].sum(axis=0) + park_a["final"][j].sum(axis=0)
            arrays[f"{a}_hourly_head{j}"] = fine5.reshape(-1, 12).sum(axis=1)
        log(f"{a}: final {tot['final']:.1f} kWh (E5 {ref:.1f}, rel {rel:.1e})")
    summary["pass"] = bool(all(v["rel"] <= e9["closure_tol"] for v in summary["closure"].values()))
    Path(out_npz).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_npz, **arrays)
    Path(out_summary).parent.mkdir(parents=True, exist_ok=True)
    Path(out_summary).write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


# ---------------------------------------------------------------- stage 2: power path
def cooling_steps(W, p=core.BASE):
    """5-min steps in which the conference parked load runs its compressor (above setpoint
    minus deadband)."""
    _, T = W.hourly_climate()
    return np.repeat(T > p.park_setpt - core.soc_loop.PARK_DEADBAND_K, 12)


def awake_steps(drive, W, p=core.BASE, cooling=True):
    """HV system awake per 5-min step: the vehicle drives in it, or (``cooling``) the parked
    cabin is cooled. ``cooling=False`` is the E9 variant in which parked cooling does not
    keep the HV path open, so every parked charge pays the wake-up load."""
    driving = drive.sum(axis=0) > 0
    return (cooling_steps(W, p) | driving) if cooling else driving


def deliver(e_steps, rated_w, awake, mode, p_wake, e9, dt_h):
    """Pack energy per 5-min step (kWh) and the converter loss (kWh) for facet energies
    ``e_steps`` (facets x steps)."""
    if mode == "ideal":
        return e_steps.sum(axis=0), 0.0
    c = e9["converter"]
    p_f = e_steps / dt_h * 1000.0
    out = np.vstack(
        [pp.converter(p_f[j], rated_w[j], c["p0_frac"], c["k_frac"]) for j in range(len(p_f))]
    )
    p_bus = out.sum(axis=0)
    conv_loss = float(e_steps.sum() - p_bus.sum() * dt_h / 1000.0)
    if mode == "direct":
        return pp.direct(p_bus, awake, p_wake, dt_h), conv_loss
    b = e9["buffer"]
    e, _ = pp.buffer(
        p_bus,
        awake,
        p_wake,
        dt_h,
        b["e_kwh"],
        b["eta_charge"],
        b["eta_transfer"],
        b["p_transfer_W"],
    )
    return e, conv_loss


def powerpath(npz, out_table, out_summary):
    e9 = yaml.safe_load(E9_YAML.read_text(encoding="utf-8"))
    vcfg = vehicle_config()
    z = np.load(npz)
    W, _ = series.load_weather(e9["weather"])
    climate = W.hourly_climate()
    p0 = core.BASE
    rated = np.array([f.area_m2 * p0.eta_pv * p0.kappa_pv * 1000.0 for f in facets(vcfg)])
    dt_h = e9["step_min"] / 60.0
    e5t = pd.read_csv(E5_TABLE)
    e5t = e5t[e5t.weather == e9["weather"]].set_index(["archetype", "step"])
    rows, park_cool_share = [], {}
    for a in e9["archetypes"]:
        km, city = sch.scenario(a)
        p = sch.archetype_params(a)
        drive = z[f"{a}_drive"]
        scen = sorted(k for k in z.files if k.startswith(f"{a}_park_s"))
        awake = awake_steps(drive, W, cooling=e9["hv_awake_when_cooling"])
        awake_nc = awake_steps(drive, W, cooling=False)
        harvest = float(drive.sum() + np.mean([z[k].sum() for k in scen]))
        runs = [("ideal", 0.0)] + [(m, w) for m in ("direct", "buffer") for w in e9["p_wake_W"]]
        if e9.get("variant_no_cooling_wake"):
            runs += [(f"{m}_nocool", w) for m in ("direct", "buffer") for w in e9["p_wake_ref_W"]]
        cool = cooling_steps(W)
        park_cool_share[a] = float(
            np.mean([z[k][:, cool & (drive.sum(axis=0) == 0)].sum() / z[k].sum() for k in scen])
        )
        for mode, pw in runs:
            e_tot, loss = np.zeros(N_STEPS), 0.0
            aw = awake_nc if mode.endswith("_nocool") else awake
            for k in scen:
                e, cl = deliver(drive + z[k], rated, aw, mode.removesuffix("_nocool"), pw, e9, dt_h)
                e_tot += e / len(scen)
                loss += cl / len(scen)
            pv_h = e_tot.reshape(-1, 12).sum(axis=1)
            r = core.simulate(SITE, km, city, climate=climate, p=p, pv_kwh=pv_h)
            annual.assert_pack_balance(r, f"E9 {a} {mode} {pw}", e9["closure_tol"] * 1e3)
            rows.append(
                {
                    "archetype": a,
                    "architecture": mode,
                    "p_wake_W": pw,
                    "harvest_kWh": harvest,
                    "converter_loss_kWh": loss,
                    "delivered_kWh": float(pv_h.sum()),
                    "path_loss_kWh": harvest - loss - float(pv_h.sum()),
                    "fss": r["fss"],
                    "grid_kWh": r["grid_kwh"],
                    "charges_per_yr": r["charges"],
                    "relief_pct": 100 * r["relief"],
                    "curtailed_kWh": r["curtailed_kwh"],
                }
            )
        ref = float(e5t.loc[(a, "mismatch"), "fss"])
        ideal = rows[-len(runs)]["fss"]
        assert rows[-len(runs)]["architecture"] == "ideal"
        assert annual.rel(ideal, ref) <= e9["closure_tol"] * 10, f"{a}: ideal {ideal} vs E5 {ref}"
        log(f"{a}: ideal fss {ideal:.4f} (E5 {ref:.4f})")
    t = pd.DataFrame(rows)
    Path(out_table).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(out_table, index=False, lineterminator="\n", float_format="%.6g")

    summary = {"p_wake_ref_W": e9["p_wake_ref_W"], "archetypes": {}}
    for a, g in t.groupby("archetype", sort=False):
        g = g.set_index(["architecture", "p_wake_W"])
        ideal = g.loc[("ideal", 0.0)]
        d = g.loc["direct"]
        b = g.loc["buffer"]
        better = b["fss"] > d["fss"]
        summary["archetypes"][a] = {
            "fss_ideal": float(ideal["fss"]),
            "fss_converter_only": float(d.loc[0.0, "fss"]),
            "converter_loss_share": float(d.loc[0.0, "converter_loss_kWh"] / ideal["harvest_kWh"]),
            "fss_direct": {f"{w:g}": float(d.loc[w, "fss"]) for w in e9["p_wake_ref_W"]},
            "fss_buffer": {f"{w:g}": float(b.loc[w, "fss"]) for w in e9["p_wake_ref_W"]},
            "loss_share_direct": {
                f"{w:g}": float(1 - d.loc[w, "delivered_kWh"] / ideal["delivered_kWh"])
                for w in e9["p_wake_ref_W"]
            },
            "loss_share_buffer": {
                f"{w:g}": float(1 - b.loc[w, "delivered_kWh"] / ideal["delivered_kWh"])
                for w in e9["p_wake_ref_W"]
            },
            "charges_direct": {
                f"{w:g}": int(d.loc[w, "charges_per_yr"]) for w in e9["p_wake_ref_W"]
            },
            "charges_ideal": int(ideal["charges_per_yr"]),
            "buffer_better_from_W": float(better[better].index.min()) if better.any() else None,
            "park_energy_share_cooling": park_cool_share[a],
        }
        for m in ("direct", "buffer"):
            if f"{m}_nocool" in g.index.get_level_values(0):
                v = g.loc[f"{m}_nocool"]
                summary["archetypes"][a][f"fss_{m}_nocool"] = {
                    f"{w:g}": float(v.loc[w, "fss"]) for w in e9["p_wake_ref_W"]
                }
                summary["archetypes"][a][f"loss_share_{m}_nocool"] = {
                    f"{w:g}": float(1 - v.loc[w, "delivered_kWh"] / ideal["delivered_kWh"])
                    for w in e9["p_wake_ref_W"]
                }
    Path(out_summary).write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("stage", choices=["fine", "powerpath"])
    ap.add_argument("--npz", default=str(REPO_ROOT / "data" / "derived" / "e9" / "fine.npz"))
    ap.add_argument("--summary", default=None)
    ap.add_argument("--table", default=str(REPO_ROOT / "results" / "e9" / "table_e9.csv"))
    ap.add_argument("--day-stride", type=int, default=None)
    a = ap.parse_args()
    if a.stage == "fine":
        s = a.summary or str(REPO_ROOT / "results" / "e9" / "summary_e9_fine.json")
        print(json.dumps(fine(a.npz, s, a.day_stride)["closure"], indent=2))
    else:
        s = a.summary or str(REPO_ROOT / "results" / "e9" / "summary_e9.json")
        print(json.dumps(powerpath(a.npz, a.table, s), indent=2))
