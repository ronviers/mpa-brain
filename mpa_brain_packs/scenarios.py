"""Four-scenario substrate geometry for mpa-brain.

Constants, anchors, energies, and the FDR pairing observable. Lifted
verbatim from `H:/mpc-visualizer/docs/mpa_brain_sketch.py` and
`mpa_brain_sweep.py` (the parameterised primitive); these were
load-bearing values that the four-scenario test plan depended on.

Origin trail (do not edit constants without re-anchoring the F-entries):
  - Anchors A, B and radii R_*_CS / R_*_K from mpc-brain's lattice file
    (see `H:/mpc-brain/mpc_lattice.py`); calibrated for the c/s/k/r
    four-scenario substrate as documented in mpc-brain's
    PROTOTYPE_FINDINGS.
  - V0_INTERSECT (1.11, 0.456) is the analytic two-circle intersection
    for the c/s wells; V0_MID = (1, 0) is the midpoint between A and B
    used by k/r.
  - FDR_H_MAG values are calibrated per-scenario (variance of V_A spans
    ~4 decades across regimes; one h_mag is inadequate). See
    PROTOTYPE_FINDINGS §3.

The substrate side does not know the visualizer exists (rule 4).
"""
from __future__ import annotations

import numpy as np


# ─── Anchors and radii (load-bearing, do not edit) ───────────────────────

A = np.array([0.0, 0.0])
B = np.array([2.0, 0.0])

LAM_COMMITTED = 20.0
LAM_SUSPENDED = 0.8
LAM_CONFLICT = 30.0
LAM_RESET = 0.15

R_A_CS = 1.2
R_B_CS = 1.0
R_A_K = 0.25
R_B_K = 0.25

# Initial positions:
#   c/s start at the analytic circle intersection
#     (1.11, 0.456) — solve x² + y² = R_A_CS² and (x-2)² + y² = R_B_CS²
#     simultaneously. mpc_lattice.py line 132 has the algebra.
#   k/r start at the midpoint.
V0_INTERSECT = np.array([1.11, 0.456])
V0_MID = np.array([1.0, 0.0])

# Per-scenario FDR perturbation magnitudes (calibrated; see header).
FDR_H_MAG = {
    "committed": 0.05,
    "suspended": 0.08,
    "conflict": 0.03,
    "reset": 0.05,
}


# ─── Vectorised energies (broadcast over replica axis) ───────────────────
#
# All energy functions accept v of shape (..., 2) and return shape (...,).
# This lets us run n_real replicas in one numpy call.


def _V_dist(v, anchor, target_r, lam):
    d = np.linalg.norm(v - anchor, axis=-1)
    return lam * (d - target_r) ** 2


def U_committed(v):
    """[c] compatible constraints, stiff wells (λ = 20)."""
    return (_V_dist(v, A, R_A_CS, LAM_COMMITTED)
            + _V_dist(v, B, R_B_CS, LAM_COMMITTED))


def U_suspended(v):
    """[s] compatible constraints, soft wells (λ = 0.8)."""
    return (_V_dist(v, A, R_A_CS, LAM_SUSPENDED)
            + _V_dist(v, B, R_B_CS, LAM_SUSPENDED))


def U_conflict(v):
    """[k] disjoint circles (r = 0.25 each), distance 2.0 → frustrated."""
    return (_V_dist(v, A, R_A_K, LAM_CONFLICT)
            + _V_dist(v, B, R_B_K, LAM_CONFLICT))


def U_reset(v):
    """[r] weak harmonic bath at the midpoint."""
    mid = 0.5 * (A + B)
    return LAM_RESET * np.sum((v - mid) ** 2, axis=-1)


# Probe observable used as the FDR coupling target. Same V_dist functional
# form as the energies but with lam=1 — so correlation structure is
# attributable to the scenario's energy, not to a scenario-specific
# observer. Single scalar per replica.
def V_A_obs(v):
    return _V_dist(v, A, R_A_CS, lam=1.0)


SCENARIOS = {
    "committed": (U_committed, V0_INTERSECT, "c"),
    "suspended": (U_suspended, V0_INTERSECT, "s"),
    "conflict":  (U_conflict,  V0_MID,       "k"),
    "reset":     (U_reset,     V0_MID,       "r"),
}
