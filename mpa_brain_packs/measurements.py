"""Multi-window FDR streaming primitive for mpa-brain.

The v8 primitive on overdamped Langevin: yields the same event shape as
`mpc_glass_packs.measurements.multi_window_fdr_iter` and
`mpc_quantum_packs.measurements.multi_window_fdr_iter`, with the
ẋ-coordinate family of F-002 / rule 5 extension folded in.

Default ẋ is `position-relative` (F-002 prescriptive entry); the
broad-τ × late-dt corner of its (τ, dt) plane carries the
scenario-discriminating plateau. Velocity / position-displacement /
boundary-cross are preserved as research-move alternatives.

Event sequence (streaming):
  init            — once at start
  phase_a (×N)    — every progress_every steps during [0, t_w);
                    substrate equilibration, no perturbation
  phase_b (×M)    — every progress_every steps during
                    [t_w, t_w + t_kw + t_obs); for variants with
                    t_kw > 0 the [t_w, t_w + t_kw) sub-interval is
                    pre-fork kernel warmup, the rest is paired evolution
  snapshot        — once at t_w + t_kw (the d-snapshot / paired-fork moment)
  sample (×K)     — at geometric dts within [t_w + t_kw, t_w + t_kw + t_obs);
                    each sample carries C, chi, and per_window
                    {C_d, C_d_diag, chi_d, d_norm, sigma_d, f}
  complete        — once at end

Decisions baked in (closed by Sweeps A–G; see docs/journey/FOOTING.md F-002):
  - C constructed by in-primitive replica averaging (option 1c).
  - Replica averaging in-primitive (option 2 in-primitive). Each `sample`
    event carries already-averaged C, chi, per_window quantities; the
    `n_realizations` field tells the consumer how many replicas were
    averaged.
  - For position-relative / boundary-cross: t_kw = 5·τ_max steps of
    kernel warmup are paid inside phase B before the d-snapshot is
    taken. dt in sample events is steps since the d-snapshot.
"""
from __future__ import annotations

import math
from typing import Iterator

import numpy as np

from .physics_primitives import (
    DT, D_EFF, K_BT,
    XDOT_KINDS,
    EMA_IN_PHASE_A,
    compute_xdot,
    snapshot_of_d_offset,
    _grad,
    _sample_dts,
)
from .scenarios import (
    SCENARIOS,
    FDR_H_MAG,
    V_A_obs,
)


# ─── The streaming primitive ─────────────────────────────────────────────


def multi_window_fdr_iter(
    scenario: str,
    t_w: int = 500,
    t_obs: int = 10000,
    tau_windows=(3.0, 10.0, 30.0, 100.0, 300.0, 1000.0),
    h_field: float | None = None,
    seed: int = 0,
    n_realizations: int = 256,
    progress_every: int = 100,
    n_sample_times: int = 24,
    xdot_kind: str = "position-relative",
) -> Iterator[dict]:
    """Streaming multi-window FDR on overdamped Langevin, four-scenario substrate.

    Parameters
    ----------
    scenario : one of {"committed", "suspended", "conflict", "reset"}.
    t_w, t_obs : equilibration / observation budgets in integration steps.
        For honest readings under per-step ẋ (velocity, position-displacement),
        rule 8 wants t_w + t_obs ≥ 10·max(tau_windows). For snapshot-relative
        ẋ (position-relative, boundary-cross), rule 8 wants
        t_w + t_kw + t_obs ≥ 10·max(tau_windows) with t_kw = 5·τ_max paid
        inside phase B before the d-snapshot.
    tau_windows : kernel widths in *steps* (not physical time). EMA decay
        per window: alpha_k = exp(-1/τ_k).
    h_field : perturbation magnitude. If None, uses FDR_H_MAG[scenario].
    seed : base RNG seed; replicas use seed + 1000·r.
    n_realizations : independent paired-trajectory replicas, averaged
        in-primitive. Each replica has its own RNG seed. Production: 256.
    progress_every : phase-progress event cadence in steps (0 to suppress).
    n_sample_times : approximate number of geometric sample times in the
        measurement window.
    xdot_kind : ẋ choice from XDOT_KINDS. Default 'position-relative' is
        the F-002 prescriptive entry.

    Notes on the Langevin step
    --------------------------
    Overdamped Euler-Maruyama:
        v(t+dt) = v(t) − ∇U(v)·dt + √(2·D·dt)·ξ,  ξ ~ N(0, I)
    Paired (matched-noise) variant: same ξ drives unp and per branches;
    common-random-numbers variance reduction.
    """
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario: {scenario}")
    if xdot_kind not in XDOT_KINDS:
        raise ValueError(f"unknown xdot_kind: {xdot_kind}")

    U_base, v0, regime_letter = SCENARIOS[scenario]

    if h_field is None:
        h_field = FDR_H_MAG[scenario]
    h_field = float(h_field)

    tau_windows = list(map(float, tau_windows))
    n_w = len(tau_windows)
    tau_max = max(tau_windows)
    alphas = np.array([math.exp(-1.0 / t) for t in tau_windows])  # shape (n_w,)

    n_real = max(1, int(n_realizations))
    dim = len(v0)
    xdot_dim = 1 if xdot_kind == "boundary-cross" else dim
    ema_in_a = EMA_IN_PHASE_A[xdot_kind]
    t_kw = snapshot_of_d_offset(xdot_kind, tau_max)
    t_snap = int(t_w) + int(t_kw)

    # Sample times relative to the d-snapshot time t_snap.
    dts = _sample_dts(int(t_obs), n_sample_times)
    sample_times = set(t_snap + int(d) for d in dts)

    yield {
        "type": "init",
        "scenario": scenario,
        "ground_truth_regime": regime_letter,
        "t_w": int(t_w),
        "t_kw": int(t_kw),
        "t_snap": int(t_snap),
        "t_obs": int(t_obs),
        "tau_windows": tau_windows,
        "h_field": h_field,
        "seed": int(seed),
        "n_realizations": n_real,
        "xdot_kind": xdot_kind,
        "sample_times": sorted(sample_times),
        "n_samples_planned": len(sample_times),
    }

    # Per-replica RNGs.
    rngs = [np.random.default_rng(int(seed) + 1000 * r) for r in range(n_real)]

    # State arrays — replica-stacked.
    v_unp = np.tile(v0.astype(float), (n_real, 1))     # shape (n_real, 2)
    v_unp_prev = v_unp.copy()
    # Trail vectors per (window, replica, xdot_dim). EMA of ẋ.
    d_unp = np.zeros((n_w, n_real, xdot_dim))

    # Per-step V_A history (only needed for boundary-cross threshold calibration).
    va_phase_a = [] if xdot_kind == "boundary-cross" else None

    s_noise = math.sqrt(2.0 * D_EFF * DT)

    # ── Phase A: equilibrate; EMA may or may not run depending on ẋ kind ──
    for t_pre in range(1, int(t_w) + 1):
        F = -_grad(U_base, v_unp)                       # shape (n_real, 2)
        # One noise draw per replica (so replicas are independent).
        noise = np.stack([rng.standard_normal(dim) for rng in rngs], axis=0)
        v_unp = v_unp + F * DT + s_noise * noise

        if ema_in_a:
            xdot = compute_xdot(xdot_kind, v_unp, v_unp_prev,
                                v_snap=None, threshold=None, dt=DT)
            d_unp = alphas[:, None, None] * d_unp + xdot[None, :, :]

        if va_phase_a is not None:
            va_phase_a.append(V_A_obs(v_unp).copy())

        v_unp_prev = v_unp.copy()

        if progress_every > 0 and (t_pre % progress_every == 0 or t_pre == t_w):
            yield {
                "type": "phase_a",
                "t": int(t_pre),
                "t_w": int(t_w),
                "energy_mean": float(np.mean(U_base(v_unp))),
            }

    # Substrate snapshot taken at t_w (defines v_snap / threshold for the
    # snapshot-relative ẋ variants). For variants with t_kw > 0, this is
    # the moment v_snap becomes available; the EMA starts accumulating now.
    snap_v = v_unp.copy()
    threshold = None
    if xdot_kind == "boundary-cross":
        threshold = float(np.median(np.array(va_phase_a)))

    # ── Kernel warmup [t_w, t_w + t_kw): single branch, EMA only ──
    for t_kw_step in range(1, int(t_kw) + 1):
        F = -_grad(U_base, v_unp)
        noise = np.stack([rng.standard_normal(dim) for rng in rngs], axis=0)
        v_unp = v_unp + F * DT + s_noise * noise

        xdot = compute_xdot(xdot_kind, v_unp, v_unp_prev,
                            v_snap=snap_v, threshold=threshold, dt=DT)
        d_unp = alphas[:, None, None] * d_unp + xdot[None, :, :]
        v_unp_prev = v_unp.copy()

        t_abs = int(t_w) + t_kw_step
        if progress_every > 0 and (t_kw_step % progress_every == 0 or t_kw_step == t_kw):
            yield {
                "type": "phase_b",
                "t": int(t_abs),
                "t_w": int(t_w),
                "t_snap": int(t_snap),
                "phase": "kernel_warmup",
                "frac_done": float(t_kw_step) / float(t_kw + t_obs),
            }

    # d_at_tw is taken AT the d-snapshot time t_w + t_kw. For variants
    # with t_kw=0 this is at t_w itself with d already warm from phase A.
    d_at_tw = d_unp.copy()

    # Fork: paired branches start identical at t_snap.
    v_per = v_unp.copy()
    v_per_prev = v_unp.copy()
    d_per = d_unp.copy()

    yield {
        "type": "snapshot",
        "t": int(t_snap),
        "t_w": int(t_w),
        "t_kw": int(t_kw),
        "t_snap": int(t_snap),
    }

    # Perturbed potential: U_per(v) = U_base(v) − h · V_A(v)
    def U_per(v):
        return U_base(v) - h_field * V_A_obs(v)

    # ── Measurement window: paired evolution + sample ──
    for t_after in range(1, int(t_obs) + 1):
        F_unp = -_grad(U_base, v_unp)
        F_per = -_grad(U_per, v_per)
        # SAME noise on both branches — common-random-numbers.
        noise = np.stack([rng.standard_normal(dim) for rng in rngs], axis=0)
        v_unp = v_unp + F_unp * DT + s_noise * noise
        v_per = v_per + F_per * DT + s_noise * noise

        xdot_unp = compute_xdot(xdot_kind, v_unp, v_unp_prev,
                                v_snap=snap_v, threshold=threshold, dt=DT)
        xdot_per = compute_xdot(xdot_kind, v_per, v_per_prev,
                                v_snap=snap_v, threshold=threshold, dt=DT)
        d_unp = alphas[:, None, None] * d_unp + xdot_unp[None, :, :]
        d_per = alphas[:, None, None] * d_per + xdot_per[None, :, :]

        # Velocity for substrate.speed_mean — must be read before
        # v_unp_prev is overwritten; independent of xdot_kind so the
        # substrate panel reads the same physical quantity regardless
        # of the trail-vector coordinate.
        velocity_unp = (v_unp - v_unp_prev) / DT

        v_unp_prev = v_unp.copy()
        v_per_prev = v_per.copy()

        t_abs = t_snap + t_after

        if t_abs in sample_times:
            VA_now = V_A_obs(v_unp)                     # shape (n_real,)
            VA_snap = V_A_obs(snap_v)                    # shape (n_real,)
            VA_per_now = V_A_obs(v_per)

            C = float(np.mean(VA_now * VA_snap))
            chi = float(np.mean(VA_per_now - VA_now) / h_field)

            per_window = []
            for k in range(n_w):
                du = d_unp[k]                            # (n_real, xdot_dim)
                dp = d_per[k]
                d0 = d_at_tw[k]

                C_d = float(np.mean(np.sum(du * d0, axis=-1)))
                C_d_diag = float(np.mean(np.sum(du * du, axis=-1)))

                # Response projected onto snapshot direction (per replica),
                # normalised by snapshot magnitude. If snapshot is zero
                # (kernel hasn't accumulated yet), fall back to scalar
                # difference of d-norms; defensive.
                d0_mag = np.linalg.norm(d0, axis=-1) + 1e-12   # (n_real,)
                d0_hat = d0 / d0_mag[:, None]                  # (n_real, xdot_dim)
                resp_along = np.sum((dp - du) * d0_hat, axis=-1)
                chi_d = float(np.mean(resp_along) / h_field)

                d_norm_per_replica = np.linalg.norm(du, axis=-1)
                d_norm = float(np.mean(d_norm_per_replica))

                # Heterogeneity across replicas (replicas play the role
                # spatial sites play on glass).
                d_mean_vec = np.mean(du, axis=0)               # (xdot_dim,)
                d_mean_mag2 = float(np.dot(d_mean_vec, d_mean_vec))
                sigma_d = float(math.sqrt(max(C_d_diag - d_mean_mag2, 0.0)))

                f = float((C_d_diag - C_d) / C_d_diag) if C_d_diag > 0 else float("nan")

                per_window.append({
                    "tau_window": float(tau_windows[k]),
                    "C_d": C_d,
                    "C_d_diag": C_d_diag,
                    "chi_d": chi_d,
                    "d_norm": d_norm,
                    "sigma_d": sigma_d,
                    "f": f if math.isfinite(f) else None,
                })

            speed_mean = float(np.mean(np.linalg.norm(velocity_unp, axis=-1)))
            yield {
                "type": "sample",
                "t": int(t_abs),
                "t_w": int(t_w),
                "t_snap": int(t_snap),
                "dt": int(t_after),
                "n_realizations": n_real,
                "C": C if math.isfinite(C) else None,
                "chi": chi if math.isfinite(chi) else None,
                "substrate": {
                    "scenario": scenario,
                    "ground_truth_regime": regime_letter,
                    "energy_mean": float(np.mean(U_base(v_unp))),
                    "speed_mean": speed_mean,
                    "position_mean": np.mean(v_unp, axis=0).tolist(),
                },
                "per_window": per_window,
            }
        elif progress_every > 0 and t_after % progress_every == 0:
            yield {
                "type": "phase_b",
                "t": int(t_abs),
                "t_w": int(t_w),
                "t_snap": int(t_snap),
                "phase": "measurement",
                "dt": int(t_after),
                "frac_done": float(t_kw + t_after) / float(t_kw + t_obs),
            }

    yield {
        "type": "complete",
        "scenario": scenario,
        "ground_truth_regime": regime_letter,
        "t_w": int(t_w),
        "t_kw": int(t_kw),
        "t_snap": int(t_snap),
        "t_obs": int(t_obs),
        "tau_windows": tau_windows,
        "n_realizations": n_real,
        "xdot_kind": xdot_kind,
    }


# ─── Sample enrichment (visualizer-side helper) ──────────────────────────
#
# Pattern lifted from mpc_glass_packs.measurements.enrich_sample. F-002
# notes that χ_d / ΔC_d is O(10⁻⁴) in position-relative coordinates — three
# decades below the classical FDT β=1 line — so the FDR ratio R = χ_d·T/ΔC_d
# does NOT carry the regime signal in the prescriptive entry's coordinate
# space. The visualizer should read f and ΔC_d as the two-axis
# discriminator (F-002), not R. enrich_sample is preserved here for
# interface compatibility with the glass / quantum tab template; brain-
# spectrum tab consumers are expected to read f and ΔC_d directly and may
# ignore the R / regime / envelope fields.

DENOM_STABLE = 0.02
R_C_THRESHOLD = 0.30
R_S_THRESHOLD = 0.85
R_R_THRESHOLD = 1.30


def classify_fdr_shape(R: float, denom: float) -> str:
    """Glass-template FDR-shape classifier. See module-level note: in
    position-relative coordinates this returns 'unstable' for most
    samples; reading f and ΔC_d directly is the F-002 prescription."""
    if denom <= DENOM_STABLE or not math.isfinite(R):
        return "unstable"
    if R < 0.0:
        return "k"
    if R < R_C_THRESHOLD:
        return "c"
    if R < R_S_THRESHOLD:
        return "s"
    if R < R_R_THRESHOLD:
        return "r"
    return "unstable"


def regime_envelope(regime: str, T: float, denom_max: float, n: int = 24) -> list:
    """Glass-template (ΔC, χ) envelope for a regime label. See module-level
    note: not informative in position-relative coordinates per F-002.
    Returns [] for unstable / k; otherwise a 24-point parametric curve."""
    if denom_max <= 0 or regime in ("unstable", "k"):
        return []
    xs = np.linspace(0.0, float(denom_max), n)
    if regime == "r":
        ys = xs / T
    elif regime == "s":
        breakpoint_dc = 0.40
        aging_slope = 0.50
        ys = np.where(
            xs < breakpoint_dc,
            xs / T,
            (breakpoint_dc + aging_slope * (xs - breakpoint_dc)) / T,
        )
    elif regime == "c":
        ys = 0.10 * xs / T
    else:
        return []
    return [[float(x), float(y)] for x, y in zip(xs, ys)]


def enrich_sample(
    sample: dict, T: float = K_BT,
    classifier=classify_fdr_shape,
    envelope_fn=regime_envelope,
) -> dict:
    """Add denom, R, regime, Z, envelope to each per_window record on a
    sample event. Mirrors `mpc_glass_packs.measurements.enrich_sample`.

    Mutates the per-window records in place and returns the same dict.
    Per F-002, brain-spectrum visualizer consumers should prefer reading
    `f` (already on each per_window) and `denom` (= ΔC_d) directly; the
    R / regime / envelope fields are kept for parity with the glass /
    quantum tabs.
    """
    if sample.get("type") != "sample":
        return sample
    dt = max(int(sample.get("dt", 1)), 1)
    for w in sample["per_window"]:
        denom = max(w["C_d_diag"] - w["C_d"], 0.0)
        if denom > DENOM_STABLE:
            R = w["chi_d"] * T / max(denom, 1e-12)
        else:
            R = float("nan")
        regime = classifier(R, denom)
        envelope = envelope_fn(regime, T, max(denom * 1.4, 0.05))
        w["denom"] = denom
        w["R"] = R if math.isfinite(R) else None
        w["regime"] = regime
        w["Z"] = float(math.log10(max(w["tau_window"], 1) / dt))
        w["envelope"] = envelope
    return sample
