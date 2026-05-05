# mpa-brain — next-session handoff

**Status of substrate side:** done. The v8 multi-window FDR primitive is
working, F-001 / F-002 / F-003 are recorded in
[`docs/journey/FOOTING.md`](journey/FOOTING.md), production fingerprints
reproduce within sampling noise (committed 0.0849, suspended 0.1497,
conflict 0.0054, reset 0.2256 at τ=1000, dt≈10000 — all within 3
decimals of the F-002 targets), repo is public at
<https://github.com/ronviers/mpa-brain>, gitleaks pre-commit installed,
`dev_profile.json` redacted.

**This file exists** so a future session has a self-contained brief for
*follow-up substrate work*. None of the items below blocks anything;
mpa-brain can sit indefinitely. Pick one up only when you have a
specific reason. Listed roughly in order of value-per-hour-of-work.

Read in this order before picking up any item:

1. **This file** — what's open and why.
2. [`docs/journey/FOOTING.md`](journey/FOOTING.md) — F-001 / F-002 /
   F-003. F-003 is the open framework question; F-002 is the
   brain-conditional finding awaiting cross-substrate confirmation.
3. [`H:/mpa-central/RULES.md`](../../mpa-central/RULES.md) §5 (the
   ẋ-coordinate-family extension earned at F-002) and §8 (the
   (τ, dt)-region operational addendum). Either may need editing as
   the items below land.
4. [`H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md`](../../mpc-visualizer/docs/mpa_brain_sweep_findings.md)
   — full Sweep A–G record. Section "What's left" lists the same items
   you'll find here.

---

## ~~Open item 1~~ — Cross-substrate (τ, dt) confirmation — **CLOSED 2026-05-05**

**Closed cleanly.** Both mpc-glass (3D EA Ising at four T-scenarios
spanning Tc) and mpc-quantum (surface-code syndromes at four
p-scenarios spanning the regime axis) reproduced the broad-τ × late-dt
plateau under their snapshot-relative ẋ choices. The cross-substrate
test landed in one session.

What got built:

1. **Glass.** [`mpc_glass_packs.measurements.multi_window_fdr_iter`](../../../mpc-glass/mpc_glass_packs/measurements.py)
   gained `xdot_kind` parameter; new "spin-relative" variant
   (ẋ_i(t) = s_i(t) − s_i(t_snap)) with 5·τ_max kernel warmup paid in
   phase B before the d-snapshot. Sweep at L=16, n_real=32, t_w=200,
   t_obs=10000 in
   [`mpc-glass/experiments/sweep_g_glass.py`](../../../mpc-glass/experiments/sweep_g_glass.py).
2. **Quantum.** [`mpc_quantum_packs.measurements.multi_window_fdr_iter`](../../../mpc-quantum/mpc_quantum_packs/measurements.py)
   gained `xdot_kind`; new "events-since-snap" variant (same per-step
   ẋ but EMA reset at t_snap). Sweep at d=3, n_shots=256, n_seeds=8 in
   [`mpc-quantum/experiments/sweep_g_quantum.py`](../../../mpc-quantum/experiments/sweep_g_quantum.py).
3. **Findings.** Both substrates show scenario discrimination in the
   broad-τ × late-dt corner of the snapshot-relative ẋ coordinate
   space. Spread on quantum: 0.010..0.343 (wider than brain's
   0.005..0.226). Spread on glass: ~0.10..0.27 (narrower; bimodal in
   T around Tc — substrate-physically consistent).
4. **Direction.** Substrate-conditional. Brain reads c→s→r monotonic
   with k lowest. Quantum reads monotonic descending in p. Glass reads
   bimodal-around-Tc. The *region* (broad-τ × late-dt) is universal;
   the *direction* is substrate-conditional, exactly the pattern
   RULES rule 7's hierarchy-direction-inversion codifies.
5. **RULES.md rule 12 added.** Promotes the (τ, dt)-region operational
   addendum from rule 8's tail to a first-class rule.
   [`H:/mpa-central/RULES.md`](../../../mpa-central/RULES.md) §12.
6. **Cross-substrate F-entries.**
   [mpc-glass F-019](../../../mpc-glass/docs/journey/FOOTING.md) and
   [mpc-quantum F-019](../../../mpc-quantum/docs/journey/FOOTING.md)
   record the substrate-side findings. Brain F-002 in this repo's
   [FOOTING.md](journey/FOOTING.md) updated to reference the lock-in.

---

## Open item 2 — Generalised FDT scaling for position-relative-d (high effort, framework-level payoff)

**The question.** F-003 records that χ_d / ΔC_d is O(10⁻⁴) for all four
scenarios in position-relative coordinates — three decades below the
classical β = 1 FDT line. Both Sweep E and Sweep G saw this. Either:

- (a) There's a generalised-FDT scaling specific to displacement
  observables (not velocity-velocity FDR's classical χ ≈ β·ΔC) that
  rescales the locus to the right magnitude, or
- (b) Position-relative-d-FDR is a different observable than V_A FDR
  and the two should be read in their own coordinate spaces with no
  forced unification (consistent with rule 5).

**Status:** open. Recorded as F-003. Not blocking any operational work
— rule 5 explicitly accommodates option (b) — but it's the
theoretically interesting open question on the substrate side.

**Where to start.** Cugliandolo–Kurchan FDT for displacement
observables is the right literature thread. The displacement-vs-velocity
distinction shows up in their early-2000s work on aging in non-stationary
ensembles. If a clean generalised-β scaling exists for the EMA-of-
displacement observable, you'd derive it analytically and then check the
prediction against the four scenarios' (ΔC_d, χ_d) loci at broadest τ.

**Output if it lands:** F-003 gets updated from "open question" to
"closed: scaling is X." The visualizer's brain-spectrum tab gains a
χ_d display panel (currently skipped per F-002 because χ_d in
position-relative coords is mostly noise without the scaling).

---

## Open item 3 — Production budget refinement (low effort, marginal payoff)

**Status.** n_real = 256 is the production setting (Sweep B converged
within ±0.02 of n_real = 1024 / 4096). Wall ~5s/cell, ~70s for the
full 16-cell Sweep G. No reason to change this unless someone wants
tighter error bars on a specific cell.

**If you want to:** rerun Sweep G at n_real = 4096 (~16× longer wall,
~20 min total) to get publication-grade error bars on F-002's
fingerprint values. The seed-deterministic reproduction means
this is mechanical — just longer.

**Probably not worth it** unless someone cites F-002 in a writeup
that wants ±0.005-level error bars. The current ±0.02 envelope is
already tight enough that the four scenarios are unambiguously
separable.

---

## What this handoff explicitly does NOT include

- Visualizer-side work. Brain-spectrum tab implementation lives in
  [`H:/mpa-visualizer/docs/handoff_next_session.md`](../../mpa-visualizer/docs/handoff_next_session.md).
- Repo plumbing. The repo is set up; PRs use the standard `gh` flow
  with `GH_TOKEN` already in env.
- mpc-brain changes. The maze demo's eventual archive to
  `mpc-brain/_archive/visualizer-demo/` is part of the visualizer
  Phase 1 archive moves, not substrate work.

---

## Acceptance criteria for whichever item gets picked up

Each item has its own implicit done-criterion stated above. The
generic ones:

- F-002 cross-substrate: rule 12 lands in RULES.md with three F-entry
  cross-links.
- F-003 closure: F-003 in this repo's FOOTING.md updated; brain-
  spectrum tab gains its χ_d panel in mpa-visualizer.
- Budget refinement: an n_real=4096 sweep_G_*.json lands in
  `docs/results/`; F-002 fingerprint table updated with tighter error
  bars.

Each is independent. No dependency between them.
