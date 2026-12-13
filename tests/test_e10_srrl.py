"""E10 SRRL check on a two-day fixture cut from the cached MIDC file (no download):
2023-01-01 (snow cover) and 2023-06-20 (clear summer day)."""

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd

from solaris.core.params import REPO_ROOT
from solaris.pv import series

FIX = Path(__file__).parent / "fixtures" / "srrl_bms_2023_two_days.csv"


def e10():
    p = REPO_ROOT / "experiments" / "e10_srrl" / "run.py"
    spec = importlib.util.spec_from_file_location("e10_srrl_run", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_snow_day_flagged_and_sentinels_ignored():
    m = e10()
    cfg = m.config()
    df = m.load(FIX, cfg)
    sun = m.sun_of(df.index, cfg)
    bad = pd.Series(m.snow_days(df, sun, cfg), index=df.index)
    by_day = bad.groupby(df.index.strftime("%m-%d")).all()
    assert by_day["01-01"] and not bad[df.index.strftime("%m-%d") == "06-20"].any()


def test_horizontal_transposition_closes_to_components():
    """On a horizontal plane the Perez chain must return DNI cos z + DHI (no ground term)."""
    m = e10()
    cfg = m.config()
    df = m.load(FIX, cfg)
    sun = m.sun_of(df.index, cfg)
    c = cfg["columns"]
    w = {k: df[c[k]].to_numpy(float).clip(min=0) for k in ("ghi", "dni", "dhi")}
    b, i, h, g, _ = series.facet_terms(0.0, 180.0, sun, w, 0.2)
    day = sun["zen"] < 85
    ref = w["dni"] * np.cos(np.radians(sun["zen"])) + w["dhi"]
    assert np.allclose((b + i + h + g)[day], ref[day], rtol=1e-6, atol=1e-6)


def test_summer_day_metrics(tmp_path):
    m = e10()
    s = m.run(FIX, tmp_path / "t.csv", tmp_path / "s.json")
    assert s["hours"] >= 8  # the snow day contributes nothing
    assert abs(s["surfaces"]["S40"]["mbe_pct"]) < 3.0
    assert s["surfaces"]["S40"]["r"] > 0.99
    assert abs(s["vertical_mean"]["mbe_pct"]) < 6.0
    assert json.loads((tmp_path / "s.json").read_text())["hours"] == s["hours"]
