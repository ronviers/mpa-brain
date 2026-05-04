"""mpa-brain — overdamped Langevin v8 substrate.

Public API mirrors mpc-glass / mpc-quantum:

    from mpa_brain_packs.measurements import multi_window_fdr_iter

The four-scenario substrate (committed, suspended, conflict, reset),
F-002 ẋ-coordinate-family extension of rule 5, and the F-001 γ_A sign
caveat all live here. See `docs/journey/FOOTING.md`.
"""
from .scenarios import (
    SCENARIOS,
    FDR_H_MAG,
    V_A_obs,
    U_committed, U_suspended, U_conflict, U_reset,
    A, B, V0_INTERSECT, V0_MID,
)
from .physics_primitives import (
    K_BT, DT, D_EFF,
    XDOT_KINDS,
    EMA_IN_PHASE_A,
    compute_xdot,
    snapshot_of_d_offset,
)
from .measurements import (
    multi_window_fdr_iter,
    enrich_sample,
    classify_fdr_shape,
    regime_envelope,
    DENOM_STABLE,
)

__all__ = [
    # scenarios
    "SCENARIOS", "FDR_H_MAG", "V_A_obs",
    "U_committed", "U_suspended", "U_conflict", "U_reset",
    "A", "B", "V0_INTERSECT", "V0_MID",
    # physics_primitives
    "K_BT", "DT", "D_EFF",
    "XDOT_KINDS", "EMA_IN_PHASE_A",
    "compute_xdot", "snapshot_of_d_offset",
    # measurements
    "multi_window_fdr_iter",
    "enrich_sample",
    "classify_fdr_shape", "regime_envelope",
    "DENOM_STABLE",
]
