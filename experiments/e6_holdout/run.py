"""E6 holdout: score the fitted mismatch curve F_mm(s) on cases it was not fitted to.

The fit in results/e6/fit_fmm.json comes from R-DENSE trips and the P2/P3 parked sites. Here
the same bishop88 string model (experiments/e6_mismatch/run.py, imported unchanged) runs on
every R-MIXED and R-OPEN trip and on P1/P5 parked. Per case and source the score is the
relative error of the fitted energy against the string model:

    err = sum_i E_i F_fit(s_i) / sum_i E_i F_mm,i - 1

with E_i the facet-mean energy of row i. The same score on the fit set is reported for
comparison. Outputs: results/e6/holdout_e6.csv (per case) and summary_e6_holdout.json.
"""

import argparse
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from solaris.core.params import REPO_ROOT
from solaris.pv import electrical as el
from solaris.vehicle import vehicle_config

CFG = REPO_ROOT / "configs" / "experiments" / "e6_holdout.yaml"
FIT = REPO_ROOT / "results" / "e6" / "fit_fmm.json"
FIT_ROWS = REPO_ROOT / "data" / "derived" / "e6" / "rows.csv.gz"


def e6_module():
    p = REPO_ROOT / "experiments" / "e6_mismatch" / "run.py"
    spec = importlib.util.spec_from_file_location("e6_mismatch_run", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def score(rows, params):
    """Energy-weighted fitted vs string-model mismatch for a block of rows."""
    wh = rows["Wh"].to_numpy()
    fm = rows["F_mm"].to_numpy()
    ff = el.fmm(rows["s"].to_numpy(), **params)
    e_model = float(np.sum(wh * fm))
    e_fit = float(np.sum(wh * ff))
    return {
        "rows": len(rows),
        "Wh": float(wh.sum()),
        "nonuniform_rows": int(rows["nonuniform"].sum()),
        "energy_share_shaded": float(wh[rows["s"].to_numpy() > 0].sum() / wh.sum()),
        "F_mm_model": e_model / wh.sum(),
        "F_mm_fit": e_fit / wh.sum(),
        "err": e_fit / e_model - 1.0,
    }


def scored_table(rows, params, set_name):
    out = []
    for (src, case), g in rows.groupby(["source", "case"]):
        out.append({"set": set_name, "source": src, "case": case, **score(g, params)})
    for src, g in rows.groupby("source"):
        out.append({"set": set_name, "source": src, "case": "all", **score(g, params)})
    return pd.DataFrame(out)


def main(out_table, out_summary):
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    fit = json.loads(FIT.read_text(encoding="utf-8"))
    params = {k: fit[k] for k in ("k", "alpha", "beta")}
    e6m = e6_module()
    vcfg = vehicle_config()
    ec = el.electrical_config()
    tau = cfg["tree_transmissivity"]
    hold = pd.concat(
        [e6m.driving_rows(cfg, vcfg, ec, tau), e6m.parking_rows(cfg, vcfg, ec, tau)],
        ignore_index=True,
    )
    # cases are trip|day|sky (driving) or site-heading (parking); score per route/site too
    hold["route"] = np.where(
        hold["source"] == "driving",
        hold["case"].str.split("_").str[0],
        hold["case"].str.split("-").str[0],
    )
    table = scored_table(hold, params, "holdout")
    fitset = pd.read_csv(FIT_ROWS)
    table = pd.concat([table, scored_table(fitset, params, "fit")], ignore_index=True)
    per_route = {}
    for (src, route), g in hold.groupby(["source", "route"]):
        per_route[f"{src}|{route}"] = {k: round(v, 5) for k, v in score(g, params).items()}
    hd = table[(table.set == "holdout") & (table.case != "all")]
    summary = {
        "fit": params,
        "holdout": {
            src: {k: round(v, 5) for k, v in score(g, params).items()}
            for src, g in hold.groupby("source")
        },
        "fit_set": {
            src: {k: round(v, 5) for k, v in score(g, params).items()}
            for src, g in fitset.groupby("source")
        },
        "by_route": per_route,
        "max_abs_err_case": round(float(hd["err"].abs().max()), 5),
        "energy_weighted_abs_err": round(float(np.average(hd["err"].abs(), weights=hd["Wh"])), 5),
    }
    for p in (out_table, out_summary):
        Path(p).parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_table, index=False, lineterminator="\n", float_format="%.6g")
    Path(out_summary).write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--table", default="results/e6/holdout_e6.csv")
    ap.add_argument("--summary", default="results/e6/summary_e6_holdout.json")
    a = ap.parse_args()
    print(json.dumps(main(a.table, a.summary), indent=2))
