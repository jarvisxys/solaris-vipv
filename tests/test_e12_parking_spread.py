"""E12: stall sampling and the f_ss range carried through the F_sh composition."""

import importlib.util

import numpy as np
import pytest

from solaris.core.params import REPO_ROOT


def e12():
    p = REPO_ROOT / "experiments" / "e12_parking_spread" / "run.py"
    spec = importlib.util.spec_from_file_location("e12_parking_spread_run", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_spaced_sample_keeps_distance_and_count():
    rng = np.random.default_rng(0)
    x, y = rng.uniform(0, 100, 500), rng.uniform(0, 100, 500)
    idx = e12().spaced_sample(x, y, 8, 10.0, np.random.default_rng(1), first=(50.0, 50.0))
    assert len(idx) == 7  # the reference counts as the first of eight
    pts = [(50.0, 50.0)] + [(x[i], y[i]) for i in idx]
    d = [np.hypot(a[0] - b[0], a[1] - b[1]) for k, a in enumerate(pts) for b in pts[k + 1 :]]
    assert min(d) >= 10.0


def test_spaced_sample_is_reproducible():
    x, y = np.arange(50.0) * 3, np.zeros(50)
    a = e12().spaced_sample(x, y, 5, 10.0, np.random.default_rng(12))
    b = e12().spaced_sample(x, y, 5, 10.0, np.random.default_rng(12))
    assert a == b


def test_quantile_fss_scales_only_parked_states():
    comp = {
        "F_sh": 0.5 * 0.9 + 0.5 * 0.4,
        "states": {"drive:R-OPEN": {"w": 0.5, "F": 0.9}, "park:P2": {"w": 0.5, "F": 0.4}},
    }
    m = e12()
    f = {"P2": [0.32, 0.64, 0.48]}  # reference first
    # identity at the reference value
    assert m.quantile_fss(0.3, comp, ("P2",), {"P2": [0.32, 0.32]}, 0.5) == pytest.approx(0.3)
    q = np.quantile(f["P2"], 0.75)
    expect = 0.3 * (0.45 + 0.5 * 0.4 * q / 0.32) / comp["F_sh"]
    assert m.quantile_fss(0.3, comp, ("P2", "P3"), f, 0.75) == pytest.approx(expect, rel=1e-12)
