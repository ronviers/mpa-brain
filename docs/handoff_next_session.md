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

## Open item 1 — Cross-substrate (τ, dt) confirmation (medium effort, high payoff)

**The claim to test.** F-002's plateau structure on the (τ, dt) plane
(broad-τ × late-dt corner carries the scenario-discriminating signal
in snapshot-relative ẋ; per-step ẋ carries it at small dt) is currently
a *brain-only* finding. If glass and quantum confirm it on their
substrates, F-002 earns its own first-class rule in
[`H:/mpa-central/RULES.md`](../../mpa-central/RULES.md). For now it
lives as the rule 5 / 8 worked-instance text and as a brain F-entry.

**Why it would matter.** A first-class (τ, dt)-region rule means future
substrates ship with a (τ, dt) reading discipline baked into the
visualizer's tab template — not just brain-spectrum's. It'd retire any
remaining "single (τ, dt) point fingerprint" patterns from the
glass/quantum tabs.

**What to actually do.**

1. Add a position-relative-style ẋ option to `mpc_glass_packs.measurements`
   and `mpc_quantum_packs.measurements`. The natural snapshot-relative
   observable on glass is the spin-flip displacement
   $S(t) - S(t_{\text{snap}})$ (or its replica-mean magnitude); on
   quantum it's the syndrome-event count since snapshot. Both already
   know about a snapshot moment per the existing event protocol.
2. Run a Sweep G-equivalent on each substrate (4 ẋ × 4 scenarios).
   `mpc-glass` doesn't have four scenarios; use its existing T grid
   (or whatever spans the regime axis) as the scenario stand-in. For
   `mpc-quantum`, distance-d × code-rate × physical-error-rate as
   the scenario axes per F-018.
3. Read the (τ, dt) tableau on both. The diagnostic signal:
   - For glass: does the broad-τ × late-dt corner discriminate the
     T-axis the way it discriminates c/s/k/r on brain?
   - For quantum: does the same corner discriminate distance / rate /
     p_phys the way F-018 says it should?
4. If both confirm: write a new RULES.md rule 12 (or whatever the
   next number is) — "(τ, dt)-region matters per ẋ choice; the
   discriminating signal does not live uniformly across the plane."
   Cross-link the three substrate F-entries that grounded it.

**Effort:** ~4 hours each substrate (mostly the new ẋ option in the
substrate's measurements module + a sweep script). Substrate-side
work; no visualizer changes needed for the confirmation itself,
though the existing glass/quantum tabs would eventually want to
display the (τ, dt) tableau like brain-spectrum will.

**Failure mode that would be informative:** if glass shows the plateau
but quantum doesn't, that's substrate-class-conditional and tells you
the rule belongs in rule 7's substrate-class hierarchy framework, not
as a substrate-agnostic top-level rule.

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

**Effort:** unknown. Could be a half-day if the answer is "use this
specific β(τ) scaling from CK 2003" — could be weeks if the right
scaling needs new theory. Probably better as standalone theory work
that loops back here once a candidate scaling exists.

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
