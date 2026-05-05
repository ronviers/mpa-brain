# mpa-brain FOOTING

Substrate-conditional findings, indexed by F-number. Each entry: short
description, the (τ, dt) coordinates / coordinate space it was earned
in, and source links. Findings here are *brain*-conditional unless
explicitly cross-substrate-confirmed.

Origin: this file's first three entries (F-001 .. F-003) were earned
in the substrate-side session that preceded this repo's creation. The
canonical substrate-side record of that session is
[`H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md`](H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md);
the structural / next-step guide is
[`H:/mpc-visualizer/docs/mpa_brain_design.md`](H:/mpc-visualizer/docs/mpa_brain_design.md).
Both files live in mpc-visualizer/docs/ as historical artifacts of the
substrate-side work.

---

## F-001 — γ_A sign caveat (inherited from mpc-brain)

Markovian overdamped Langevin gives γ_A with **opposite sign** from
the v8 / paper Table 1 prediction. This is the substrate-conditional
reading rule that predates RULES.md rule 7's substrate-class
hierarchy direction: on overdamped Langevin, the un-inverted reading
direction is the empirical truth, regardless of which sign Table 1
predicts.

The four-scenario substrate (committed, suspended, conflict, reset)
inherits this caveat. Hierarchy walks in the (τ, dt) plane on this
substrate read **un-inverted** — narrow τ → c, broad τ → r — which is
what RULES.md rule 7 codifies for substrates of this class.

**Source:** mpc-brain's `mpc_lattice.py` and PROTOTYPE_FINDINGS;
[`mpa_brain_design.md`](H:/mpc-visualizer/docs/mpa_brain_design.md)
§"What migrates from mpc_lattice.py".

---

## F-002 — ẋ-coordinate-space dependence on overdamped Langevin

**Earned:** Sweeps A–G, 2026-05-04. Source files live in
[`H:/mpc-visualizer/docs/`](H:/mpc-visualizer/docs/) (`mpa_brain_sweep.py`,
`mpa_brain_sweep_bc.py`, `mpa_brain_sweep_e.py`, `mpa_brain_sweep_f.py`,
`mpa_brain_sweep_g.py`). Result JSONs in
[`H:/mpc-visualizer/docs/results/`](H:/mpc-visualizer/docs/results/)
(`sweep_A_…`, `sweep_B_…`, `sweep_C_…`, `sweep_E_…`, `sweep_F_…`,
`sweep_G_…`). The repo-side reproduction is
[`experiments/sweep_a_g.py`](../../experiments/sweep_a_g.py); production
fingerprint JSON drops to [`docs/results/`](../results/) with timestamp.

**Statement.** The literal-rule-1 velocity ẋ on overdamped Langevin is
*not* operationally degenerate; its scenario-discriminating signal
lives at small dt (dt ≲ τ), where un-inverted v8 hierarchy walks are
clearly visible on c/s/r and conflict reads flat-everywhere. The
position-relative ẋ (`x(t) − x(t_snap)`) encodes the same hierarchy
walks at large dt × broad τ as a stable plateau, with scenario-
separable plateau values:

| scenario | gt | f at (τ=1000, dt≈10000) |
|---|---|---|
| committed | c | 0.085 |
| suspended | s | 0.150 |
| conflict  | k | 0.005 |
| reset     | r | 0.226 |

Conflict's k-signature is **plateau-everywhere-near-zero** across all
τ, qualitatively distinct from c/s/r's buildup-then-plateau. ΔC_d
(= C_d_diag − C_d, the trail-magnitude flux scale) is the natural
second axis paired with f; ΔC_d spans 6–8 decades for c/s/r and only
~4 decades for conflict, with sign oscillation at intermediate
(τ, dt).

**Reading rule (operational).** Read each ẋ choice in its honest
(τ, dt) region:
- per-step ẋ (velocity, position-displacement, boundary-cross): small
  dt (dt ≲ τ), before the EMA decorrelates the trail from snapshot.
- snapshot-relative ẋ (position-relative): large dt × broad τ
  (dt ≳ 5τ), once the trail has accumulated coherent drift.

Reading at the wrong region returns the EMA-decorrelation limit
(f ≈ 1) or the trail-buildup limit (f ≈ 0); neither carries scenario
information.

**Visualizer reading.** Read **f and ΔC_d**, not χ_d. χ_d in
position-relative coordinates is mostly noise (see F-003).

**Production budget.** t_w = 500, t_obs = 10000, n_real = 256,
τ_windows = geomspace(3, 1000, 11) (or the original 6-point
{3, 10, 30, 100, 300, 1000} grid — both work; finer grid resolves the
plateau onset around τ ≈ 50 better). Wall ~5s per cell, ~70s for the
full G-style 16-cell sweep.

**Rule 8 budget for position-relative:** t_w + t_kw + t_obs ≥ 10·τ_max
with t_kw = 5·τ_max paid inside phase B before the d-snapshot. The
deferred-snapshot machinery ensures the kernel is honestly warmed by
the snapshot time regardless of t_obs; rule-8 budgeting in this
coordinate space is therefore lighter than for velocity.

**Cross-substrate confirmation landed 2026-05-05.** Both mpc-glass (3D EA
at four T-scenarios spanning Tc) and mpc-quantum (surface-code syndromes
at four p-scenarios spanning the regime axis) reproduce the broad-τ ×
late-dt plateau in their snapshot-relative ẋ coordinates. The plateau's
existence and the scenario-discriminating reading are substrate-invariant;
the *direction* of the f-vs-scenario ordering is substrate-conditional
(brain monotonic c→s→r with k lowest; glass bimodal-around-Tc; quantum
monotonic descending in p). Promoted from rule 8 operational addendum
to first-class RULES rule 12 this session. See:
- mpc-glass [`F-019` (cross-substrate FOOTING entry)](../../../mpc-glass/docs/journey/FOOTING.md)
- mpc-quantum [`F-019`](../../../mpc-quantum/docs/journey/FOOTING.md)
- [`H:/mpa-central/RULES.md`](../../../mpa-central/RULES.md) rule 12.

**RULES.md edits applied (this entry's session, 2026-05-04):**
- Rule 5 extended with the ẋ-coordinate-family discipline (the
  breakpoint must live in the same ẋ-coordinate space as the empirical
  trajectory; bounds and FDR-shape categories computed in one
  ẋ-coordinate space do not transfer to another).
- Rule 8 supplemented with the (τ, dt)-region operational addendum
  (read each ẋ choice in its honest region; reading the wrong region
  returns EMA-decorrelation limit or trail-buildup limit).

**RULES.md edits applied (cross-substrate confirmation session, 2026-05-05):**
- Rule 12 added — promotes the (τ, dt)-region rule from rule 8's
  addendum to a first-class universality claim, with mpc-glass and
  mpc-quantum F-019 entries as cross-substrate evidence.

**Sources:**
- [`H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md`](H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md)
- [`experiments/sweep_a_g.py`](../../experiments/sweep_a_g.py)
- [`H:/mpa-central/RULES.md`](H:/mpa-central/RULES.md) §5 and §8
- Result JSONs in
  [`H:/mpc-visualizer/docs/results/sweep_{A,B,C,E,F,G}_…`](H:/mpc-visualizer/docs/results/)

---

## F-003 — multi-window position-relative-d locus does not reproduce single-window V_A FDR atlas

**Earned:** Sweep E, 2026-05-04. Source:
[`H:/mpc-visualizer/docs/mpa_brain_sweep_e.py`](H:/mpc-visualizer/docs/mpa_brain_sweep_e.py)
and [`H:/mpc-visualizer/docs/results/sweep_E_…`](H:/mpc-visualizer/docs/results/).

**Statement.** At broadest τ (τ = 1000), the four scenarios produce
qualitatively different (ΔC_d, χ_d) loci in position-relative
coordinates — discriminable but **not matching** the single-window
FDR four-shape atlas from `mpc_lattice.py`. χ_d / ΔC_d is O(10⁻⁴) for
all scenarios — three decades below FDT's β = 1 prediction.

**Why this is not a falsification.** Position-relative is a
*displacement* observable; its EMA-level response does not satisfy the
classical χ ≈ β·ΔC relation that velocity-velocity FDR was written
for. Per the rule 5 extension earned in F-002, the atlas and the
multi-window-d locus live in different coordinate spaces. Whether
they *should* agree is an open framework question, not a substrate-
level falsification of the four-scenario atlas.

**Open question.** Either (a) derive the right generalised-FDT
scaling for position-relative-d, or (b) accept that the
position-relative-d locus is a different observable than the
single-window V_A locus and read each in its own coordinate space.
Option (b) is consistent with rule 5; option (a) would unify the two
readings under a single FDT-class statement.

**Status:** open framework question. Not blocking for substrate
work or visualizer integration. If a follow-up session derives the
right scaling or reframes the locus question, this entry gets
updated.

**Sources:**
- [`H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md`](H:/mpc-visualizer/docs/mpa_brain_sweep_findings.md) §"Sweep E"
- [`H:/mpc-visualizer/docs/results/sweep_E_…`](H:/mpc-visualizer/docs/results/)
