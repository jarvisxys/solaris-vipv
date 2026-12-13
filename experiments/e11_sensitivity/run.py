"""E11: one-at-a-time sensitivity of the final solar share f_ss (journal revision).

Every variant is an hourly PV series (kWh) run through the same conference SoC loop
(core.simulate, pv_kwh=) for archetypes A1-A4 on the TMY. The base is the E5 final step,
rebuilt from the E9 fine stage and checked against results/e5/table_e5.csv.

    factor              low / high variant                          source
    chain efficiency    kappa 0.70 / 0.86 (base 0.80), series scaled  this run
    cell temperature    close-mount driving + semi-integrated parked E9 case "hot"
    tree transmissivity tau 0.1 / 0.3 (base 0.03)                    E9 cases
    parking heading     worst / best single heading (base: average)  E9 head{j}
    mismatch            none / fit -+ holdout error                  E9 "shaded", E6 holdout
    traffic             SUMO low / high demand per route (base medium) E3 ratios x E9 routes
    weather year        NSRDB 2023 measured year (base TMY)          E5
    wake-up load        direct-to-HV at 25 / 700 W (base ideal)      E9

Also reported: the elasticity of f_ss to a uniform loss factor, d ln f_ss / d ln F, from the
kappa pair, against 1 - (curtailed share of harvest).

Outputs: results/e11/table_e11.csv, summary_e11.json.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from solaris import annual, core
from solaris.core.params import REPO_ROOT
from solaris.trajectory import schedules as sch

E11_YAML = REPO_ROOT / "configs" / "experiments" / "e11.yaml"
SITE = "Phoenix"


def load_inputs(root=REPO_ROOT):
    r = Path(root)
    return {
        "npz": np.load(r / "data" / "derived" / "e9" / "fine.npz"),
        "fine": json.loads((r / "results" / "e9" / "summary_e9_fine.json").read_text("utf-8")),
        "e9": pd.read_csv(r / "results" / "e9" / "table_e9.csv"),
        "e5": pd.read_csv(r / "results" / "e5" / "table_e5.csv"),
        "e3": pd.read_csv(r / "results" / "e3" / "table_e3_trips.csv"),
        "hold": json.loads((r / "results" / "e6" / "summary_e6_holdout.json").read_text("utf-8")),
    }


def traffic_factors(e3, composition, case, base):
    """Driving-energy factor for low and high SUMO demand: per route the mean E3 shading
    ratio (case / open) at that demand over the base demand, weighted by the archetype's
    shaded driving energy per route."""
    c = e3[e3.case == case]
    ratio = c.groupby(["route", "demand"]).ratio_to_A.mean().unstack()
    w, out = {}, {}
    for k, v in composition["states"].items():
        if k.startswith("drive:"):
            w[k[6:]] = v["w"] * v["F"]
    tot = sum(w.values())
    for lvl in ("low", "high"):
        f = 0.0
        for route, wr in w.items():
            r = ratio.loc[route]
            f += wr * (r[lvl] / r[base] if np.isfinite(r.get(lvl, np.nan)) else 1.0)
        out[lvl] = f / tot
    return out


def main(out_table, out_summary, inputs=None):
    cfg = yaml.safe_load(E11_YAML.read_text(encoding="utf-8"))
    d = inputs or load_inputs()
    z = d["npz"]
    from solaris.pv import series

    W, _ = series.load_weather(cfg["weather"])
    climate = W.hourly_climate()
    kappa0 = core.BASE.kappa_pv
    e5 = d["e5"].set_index(["archetype", "weather", "step"])
    e9 = d["e9"].set_index(["archetype", "architecture", "p_wake_W"])
    err_hold = d["hold"]["energy_weighted_abs_err"]
    rows, summary = [], {"archetypes": {}, "mismatch_holdout_err": err_hold}

    for a in cfg["archetypes"]:
        km, city = sch.scenario(a)
        p = sch.archetype_params(a)

        def fss(pv_h, label, a=a, km=km, city=city, p=p):
            r = core.simulate(SITE, km, city, climate=climate, p=p, pv_kwh=pv_h)
            annual.assert_pack_balance(r, f"E11 {a} {label}", 1e-3)
            return r

        base_h = z[f"{a}_hourly_final"]
        base = fss(base_h, "base")
        ref = float(e5.loc[(a, cfg["weather"], "mismatch"), "fss"])
        assert annual.rel(base["fss"], ref) <= cfg["base_tol"], f"{a}: {base['fss']} vs {ref}"
        drive_h = z[f"{a}_drive"].sum(axis=0).reshape(-1, 12).sum(axis=1)
        heads = sorted(k for k in z.files if k.startswith(f"{a}_hourly_head"))
        head_f = {k: fss(z[k], k)["fss"] for k in heads}
        tf = traffic_factors(
            d["e3"], d["fine"]["composition"][a], cfg["traffic_case"], cfg["traffic_base"]
        )
        k_lo, k_hi = cfg["kappa"]
        r_klo = fss(base_h * k_lo / kappa0, "kappa lo")
        r_khi = fss(base_h * k_hi / kappa0, "kappa hi")
        w_lo, w_hi = cfg["p_wake_W"]
        variants = {
            "chain efficiency": (r_klo["fss"], r_khi["fss"], f"κ {k_lo:g} / {k_hi:g}"),
            "cell temperature": (fss(z[f"{a}_hourly_hot"], "hot")["fss"], None, "hot skin"),
            "tree transmissivity": (
                fss(z[f"{a}_hourly_tau0.1"], "tau0.1")["fss"],
                fss(z[f"{a}_hourly_tau0.3"], "tau0.3")["fss"],
                "τ 0.1 / 0.3",
            ),
            "parking heading": (min(head_f.values()), max(head_f.values()), "worst / best"),
            "mismatch": (
                fss(base_h * (1 - err_hold), "mm lo")["fss"],
                fss(z[f"{a}_hourly_shaded"], "mm none")["fss"],
                "fit − holdout err / none",
            ),
            "traffic": tuple(
                fss(base_h + drive_h * (tf[lvl] - 1.0), f"traffic {lvl}")["fss"]
                for lvl in ("low", "high")
            )
            + ("SUMO low / high",),
            "weather year": (
                float(e5.loc[(a, cfg["weather_alt"], "mismatch"), "fss"])
                if (a, cfg["weather_alt"], "mismatch") in e5.index
                else None,  # E5 ran the measured year for A1 and A2 only
                None,
                "NSRDB 2023",
            ),
            "wake-up load": (
                float(e9.loc[(a, "direct", float(w_hi)), "fss"]),
                float(e9.loc[(a, "direct", float(w_lo)), "fss"]),
                f"direct {w_hi:g} W / {w_lo:g} W",
            ),
        }
        for factor, (v1, v2, label) in variants.items():
            vals = [v for v in (v1, v2) if v is not None]
            if not vals:
                continue
            rows.append(
                {
                    "archetype": a,
                    "factor": factor,
                    "label": label,
                    "fss_base": base["fss"],
                    "fss_a": v1 if v1 is not None else np.nan,
                    "fss_b": v2 if v2 is not None else np.nan,
                    "fss_min": min(vals),
                    "fss_max": max(vals),
                    "swing_pp": 100 * (max(max(vals), base["fss"]) - min(min(vals), base["fss"])),
                }
            )
        harvest = float(base_h.sum())
        elast = np.log(r_khi["fss"] / r_klo["fss"]) / np.log(k_hi / k_lo)
        summary["archetypes"][a] = {
            "fss_base": base["fss"],
            "fss_e5": ref,
            "elasticity_kappa": float(elast),
            "one_minus_curtailed_share": float(1 - base["curtailed_kwh"] / harvest),
            "traffic_factor": tf,
            "heading_fss": {k.rsplit("_", 1)[1]: v for k, v in head_f.items()},
        }
    t = pd.DataFrame(rows)
    for a in cfg["archetypes"]:
        g = t[t.archetype == a].sort_values("swing_pp", ascending=False)
        summary["archetypes"][a]["ranking"] = list(g["factor"])
        summary["archetypes"][a]["swing_pp"] = dict(
            zip(g["factor"], g["swing_pp"].round(3), strict=True)
        )
    for p in (out_table, out_summary):
        Path(p).parent.mkdir(parents=True, exist_ok=True)
    t.to_csv(out_table, index=False, lineterminator="\n", float_format="%.6g")
    Path(out_summary).write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", default=str(REPO_ROOT / "results" / "e11" / "table_e11.csv"))
    ap.add_argument("--summary", default=str(REPO_ROOT / "results" / "e11" / "summary_e11.json"))
    a = ap.parse_args()
    print(json.dumps(main(a.table, a.summary), indent=2, ensure_ascii=False))
