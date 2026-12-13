"""F_sh of a schedule composes exactly from the factors of its states (Eq. compose)."""

import importlib.util

import pytest

from solaris.core.params import REPO_ROOT


def e9():
    p = REPO_ROOT / "experiments" / "e9_powerpath" / "run.py"
    spec = importlib.util.spec_from_file_location("e9_powerpath_run", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_composition_equals_energy_ratio():
    states = {
        "drive:R-OPEN": (120.0, 108.0),
        "drive:R-DENSE": (80.0, 52.0),
        "park:P1": (900.0, 855.0),
        "park:P2": (400.0, 92.0),
        "park:P3": (0.0, 0.0),  # night site: no open-sky energy, weight 0
    }
    c = e9().composition(states)
    ratio = sum(s for _, s in states.values()) / sum(o for o, _ in states.values())
    assert c["F_sh"] == pytest.approx(ratio, rel=1e-12)
    assert sum(v["w"] for v in c["states"].values()) == pytest.approx(1.0, rel=1e-12)
    assert c["states"]["park:P2"]["F"] == pytest.approx(0.23)


class _W:
    """Two hours: 35 C (compressor on) then 20 C (off)."""

    def hourly_climate(self):
        import numpy as np

        return None, np.array([35.0, 20.0])


def test_cooling_keeps_hv_awake_only_in_the_base_case():
    import numpy as np

    m = e9()
    drive = np.zeros((5, 24))
    drive[:, 20] = 1.0  # driving in the second hour, step 8
    base = m.awake_steps(drive, _W(), cooling=True)
    nocool = m.awake_steps(drive, _W(), cooling=False)
    assert base[:12].all() and not base[12:20].any() and base[20]
    assert not nocool[:12].any() and nocool[20] and nocool.sum() == 1
