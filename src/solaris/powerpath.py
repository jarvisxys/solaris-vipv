"""PV power path from the facet converters to the traction pack (journal revision, E9).

Powers are in W, energies in kWh, and every step lasts ``dt_h`` hours. The facet energies of
the facet model already carry the system derating kappa_pv, which holds each MPPT converter
at its peak efficiency; ``converter`` therefore applies only the part-load ratio
eta(P) / eta_peak, which never exceeds 1.

While the vehicle drives, or while the parked cabin is cooled, the high-voltage (HV) system
is awake and the bus power reaches the pack. Otherwise the pack's contactors are open, and
the two parked architectures differ:

  direct   the PV feeds the HV network (as demonstrated by Peibst et al. 2022) and wakes the
           HV system (BMS, contactors, DC-DC) only while the bus power exceeds the wake-up
           load P_wake, which is netted out (load values: Kutter et al. 2021);
  buffer   the PV charges a low-voltage buffer battery (the auxiliary-battery architecture of
           Yavasoglu et al. 2025), which is emptied into the pack at the transfer power P_tr
           whenever it is full, or with no wake-up cost as soon as the HV system is awake.
"""

import numpy as np


def peak_efficiency(p0_frac, k_frac):
    """Peak of eta(P) = 1 - P0/P - k P, reached at P = P_r sqrt(p0_frac / k_frac)."""
    return 1.0 - 2.0 * np.sqrt(p0_frac * k_frac)


def converter(p_w, p_rated_w, p0_frac, k_frac):
    """Output power (W) of one MPPT converter with loss P0 + k P^2, P0 = p0_frac P_r and
    k = k_frac / P_r, relative to the facet model (which holds the peak efficiency)."""
    p = np.asarray(p_w, float)
    out = np.maximum(p - p0_frac * p_rated_w - (k_frac / p_rated_w) * p * p, 0.0)
    return out / peak_efficiency(p0_frac, k_frac)


def direct(p_bus_w, awake, p_wake_w, dt_h):
    """Energy into the pack per step (kWh) when parked PV charges the HV pack directly."""
    p = np.asarray(p_bus_w, float)
    net = np.where(p > p_wake_w, p - p_wake_w, 0.0)
    return np.where(awake, p, net) * dt_h / 1000.0


def buffer(p_bus_w, awake, p_wake_w, dt_h, e_buf_kwh, eta_b, eta_tr, p_tr_w):
    """Energy into the pack per step (kWh) through a low-voltage buffer battery.

    Asleep, the bus energy charges the buffer (eta_b); a full buffer is moved to the pack
    (eta_tr) at p_tr_w while the HV system is woken for the transfer, which costs p_wake_w
    for its duration. Awake, the bus feeds the pack directly and the buffer is emptied into
    it without a wake-up cost. Returns (pack energy per step, buffer energy left at the end).
    """
    p = np.asarray(p_bus_w, float)
    aw = np.asarray(awake, bool)
    out = np.zeros(p.size)
    t_tr = e_buf_kwh * eta_tr / (p_tr_w / 1000.0)  # h to move one full buffer
    cost = p_wake_w / 1000.0 * t_tr
    b = 0.0
    for i in range(p.size):
        e = p[i] * dt_h / 1000.0
        if aw[i]:
            out[i] = e + b * eta_tr
            b = 0.0
            continue
        b += e * eta_b
        while b >= e_buf_kwh:
            out[i] += max(e_buf_kwh * eta_tr - cost, 0.0)
            b -= e_buf_kwh
    return out, b
