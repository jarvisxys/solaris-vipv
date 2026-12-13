"""E9: the PV power path from the facet converters to the traction pack."""

import numpy as np
import pytest

from solaris import powerpath as pp

P0, K = 0.005, 0.02


def test_converter_never_exceeds_the_facet_model():
    p = np.linspace(0, 1200, 2401)
    out = pp.converter(p, 1000.0, P0, K)
    assert np.all(out <= p + 1e-9)
    assert np.all(out >= 0)
    peak = 1000.0 * np.sqrt(P0 / K)
    assert pp.converter(peak, 1000.0, P0, K) == pytest.approx(peak, rel=1e-12)


def test_converter_part_load_drops_at_low_power():
    eta = pp.converter(np.array([20.0, 100.0, 500.0]), 1000.0, P0, K) / np.array([20, 100, 500])
    assert eta[0] < eta[1] < eta[2] <= 1.0
    assert pp.converter(4.0, 1000.0, P0, K) == 0.0  # below the no-load loss


def test_direct_charging_thresholds_and_nets_the_wake_load():
    p = np.array([50.0, 150.0, 400.0, 50.0])
    awake = np.array([False, False, False, True])
    e = pp.direct(p, awake, 100.0, dt_h=1.0)
    assert e == pytest.approx([0.0, 0.05, 0.3, 0.05])
    assert pp.direct(p, awake, 0.0, 1.0).sum() == pytest.approx(p.sum() / 1000)


def test_buffer_conserves_energy_without_losses():
    rng = np.random.default_rng(3)
    p = rng.uniform(0, 300, 2000)
    awake = rng.random(2000) < 0.1
    out, left = pp.buffer(p, awake, 0.0, 1 / 12, 1.0, 1.0, 1.0, 2000.0)
    assert out.sum() + left == pytest.approx(p.sum() / 12 / 1000, rel=1e-12)


def test_buffer_pays_the_wake_load_per_transfer():
    p = np.full(24, 1000.0)  # 1 kWh per step, asleep throughout
    out, left = pp.buffer(p, np.zeros(24, bool), 400.0, 1.0, 1.0, 1.0, 1.0, 2000.0)
    assert left == pytest.approx(0.0)
    assert out.sum() == pytest.approx(24 * (1.0 - 0.4 * 0.5))


def test_buffer_beats_direct_at_low_power_and_high_wake_load():
    p = np.full(288, 80.0)  # a shaded day at 80 W
    asleep = np.zeros(288, bool)
    d = pp.direct(p, asleep, 100.0, 1 / 12).sum()
    b, _ = pp.buffer(p, asleep, 100.0, 1 / 12, 0.5, 0.95, 0.95, 2000.0)
    assert d == 0.0 and b.sum() > 0.3
