"""Physical constants and ẋ-coordinate machinery for mpa-brain.

Holds substrate-physical constants (K_BT, DT, D_EFF), the central-
difference gradient operator, geometric sample-time spacing, and the
ẋ-coordinate family per F-002 / rule 5 extension.

The four ẋ kinds and their snapshot-of-d offsets are kept here verbatim
from `H:/mpc-visualizer/docs/mpa_brain_sweep.py`. The prescriptive entry
for the v8 multi-window FDR primitive is `position-relative`
(F-002, this repo's docs/journey/FOOTING.md). The other three kinds —
velocity, position-displacement, boundary-cross — are preserved as
research-move alternatives, since rule 5's coordinate-space discipline
applies *within* each family member; switching ẋ moves to a different
coordinate space, not a different reading of the same one.
"""
from __future__ import annotations

import numpy as np

from .scenarios import V_A_obs


# ─── Physical constants (mpc_lattice.py / mpc-brain origin) ──────────────

K_BT = 1.0
DT = 0.01
D_EFF = 0.3


# ─── ẋ family ────────────────────────────────────────────────────────────

XDOT_KINDS = (
    "velocity",
    "position-relative",
    "position-displacement",
    "boundary-cross",
)


def compute_xdot(kind, v, v_prev, v_snap, threshold, dt):
    """Return xdot of shape (n_real, xdot_dim).

    xdot_dim is 2 (matches dim) for vector variants, 1 for boundary-cross.

    kind == 'velocity'              : xdot = (v - v_prev) / dt   [literal rule 1]
    kind == 'position-relative'     : xdot = v - v_snap          [F-002 prescriptive]
    kind == 'position-displacement' : xdot = v - v_prev          [discrete step]
    kind == 'boundary-cross'        : xdot = sign(V_A(v) - thr) -
                                            sign(V_A(v_prev) - thr) [detection-event analogue]
    """
    if kind == "velocity":
        return (v - v_prev) / dt
    if kind == "position-relative":
        if v_snap is None:
            return np.zeros_like(v)
        return v - v_snap
    if kind == "position-displacement":
        return v - v_prev
    if kind == "boundary-cross":
        if threshold is None:
            return np.zeros((v.shape[0], 1))
        s_now = np.sign(V_A_obs(v) - threshold)
        s_prev = np.sign(V_A_obs(v_prev) - threshold)
        return (s_now - s_prev)[:, None]  # (n_real, 1)
    raise ValueError(f"unknown xdot kind: {kind}")


# Whether the EMA accumulates during phase A.
#
# velocity / position-displacement: EMA runs continuously through phase A,
# d(t_w) reflects recent state changes ⇒ snapshot taken at t_w directly.
#
# position-relative / boundary-cross: reference (snapshot or threshold) only
# becomes available at t_w, so EMA starts fresh at t_w. Their d(t_w) ≡ 0 by
# construction — the snapshot of d must be deferred until after a kernel
# warmup window of 5·τ_max steps inside phase B. Sample times are then
# measured relative to t_w + t_kw, not t_w.
EMA_IN_PHASE_A = {
    "velocity": True,
    "position-displacement": True,
    "position-relative": False,
    "boundary-cross": False,
}


def snapshot_of_d_offset(xdot_kind, tau_max):
    """Steps after t_w at which to take the snapshot of the trail vector d.

    For variants whose EMA runs in phase A, the trail at t_w is already
    warm — snapshot at t_w (offset 0). For variants whose EMA starts at
    t_w, defer the trail snapshot by 5·τ_max so the kernel has warmed up
    before we sample d_at_tw."""
    if EMA_IN_PHASE_A[xdot_kind]:
        return 0
    return int(5 * tau_max)


# ─── Numerical gradient (vectorised over replica axis) ───────────────────

def _grad(U, v, eps=1e-5):
    """Central-difference gradient of U at each row of v.

    U : callable, accepts shape (..., dim) → (...,)
    v : shape (..., dim)
    returns grad of shape (..., dim)
    """
    g = np.empty_like(v)
    dim = v.shape[-1]
    for i in range(dim):
        e = np.zeros(dim)
        e[i] = eps
        g[..., i] = (U(v + e) - U(v - e)) / (2 * eps)
    return g


# ─── Geometric sample-time spacing ────────────────────────────────────────

def _sample_dts(t_obs: int, n_target: int = 24) -> np.ndarray:
    """Geometrically spaced positive integer dts in [1, t_obs]. Mirrors
    glass / quantum — they use np.geomspace + unique. Caller adds t_w
    (or t_w + t_kw) to convert to absolute times."""
    if t_obs <= 0:
        return np.array([], dtype=int)
    if t_obs <= n_target:
        return np.arange(1, t_obs + 1, dtype=int)
    raw = np.geomspace(1.0, float(t_obs), n_target)
    return np.unique(np.round(raw).astype(int))
