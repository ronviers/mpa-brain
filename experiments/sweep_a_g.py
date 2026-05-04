"""Production sweep — Sweep G-style (4 ẋ × 4 scenarios, finer τ grid).

Reproduces the substrate-side fingerprint earned in Sweeps A–G
(2026-05-04). Consumes the streaming primitive from
`mpa_brain_packs.measurements.multi_window_fdr_iter` and reduces to
the per-cell tableaux + plateau summaries used in F-002.

Setup: t_w=500, t_obs=10000, n_real=256, seed=0,
τ_windows = geomspace(3, 1000, 11).

Acceptance fingerprint at (τ=1000, dt≈10000) for position-relative ẋ
(per the repo handoff):
  committed   f ≈ 0.085 ± 0.02
  suspended   f ≈ 0.150 ± 0.02
  conflict    f ≈ 0.005 ± 0.02
  reset       f ≈ 0.226 ± 0.02

Run:
    python H:/mpa-brain/experiments/sweep_a_g.py            # full Sweep G
    python H:/mpa-brain/experiments/sweep_a_g.py --quick    # position-relative only
    python H:/mpa-brain/experiments/sweep_a_g.py --big      # n_real=1024
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

# Force UTF-8 stdout so the Greek glyphs (tau, Delta, chi, sigma) print
# correctly on Windows consoles (default cp1252 cannot encode them).
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# Allow running as a script from anywhere
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mpa_brain_packs.measurements import multi_window_fdr_iter  # noqa: E402
from mpa_brain_packs.physics_primitives import XDOT_KINDS  # noqa: E402


# 11 log-spaced τ values from 3 to 1000 (Sweep G's finer grid).
TAU_WINDOWS = tuple(np.geomspace(3.0, 1000.0, 11).tolist())


def run_one_via_iter(
    scenario,
    xdot_kind,
    t_w=500,
    t_obs=10000,
    tau_windows=TAU_WINDOWS,
    h_field=None,
    seed=0,
    n_realizations=256,
    n_sample_times=24,
    record_all_samples=True,
):
    """Drive the streaming primitive to completion and reduce to a
    sweep-G-style result dict (matches the original mpa_brain_sweep.run_one
    return shape)."""
    init_event = None
    complete_event = None
    all_samples = [] if record_all_samples else None
    last_sample = None
    threshold = None  # boundary-cross only

    for ev in multi_window_fdr_iter(
        scenario=scenario,
        t_w=t_w, t_obs=t_obs,
        tau_windows=tau_windows,
        h_field=h_field,
        seed=seed,
        n_realizations=n_realizations,
        progress_every=0,
        n_sample_times=n_sample_times,
        xdot_kind=xdot_kind,
    ):
        et = ev["type"]
        if et == "init":
            init_event = ev
        elif et == "sample":
            last_sample = ev
            if all_samples is not None:
                all_samples.append(ev)
        elif et == "complete":
            complete_event = ev

    return {
        "scenario": scenario,
        "ground_truth_regime": (init_event or {}).get("ground_truth_regime"),
        "xdot_kind": xdot_kind,
        "t_w": int(t_w),
        "t_kw": int((init_event or {}).get("t_kw", 0)),
        "t_snap": int((init_event or {}).get("t_snap", t_w)),
        "t_obs": int(t_obs),
        "tau_windows": list(map(float, tau_windows)),
        "n_realizations": int(n_realizations),
        "h_field": (init_event or {}).get("h_field"),
        "threshold": threshold,
        "last_sample": _strip_sample(last_sample),
        "all_samples": [_strip_sample(s) for s in all_samples] if all_samples else None,
        "complete": complete_event,
    }


def _strip_sample(s):
    """Trim a sample event to the run_one schema (drop the substrate
    panel and the type tag — keep t, dt, C, chi, per_window)."""
    if s is None:
        return None
    return {
        "t": s["t"],
        "dt": s["dt"],
        "C": s["C"],
        "chi": s["chi"],
        "per_window": s["per_window"],
    }


# ─── Tableau printers (lifted from mpa_brain_sweep_g.py) ──────────────────


def _tableau_str(samples, tau_windows, key, fmt, header_fmt=None):
    if header_fmt is None:
        header_fmt = ">7" if "f" in fmt else ">11"
    lines = []
    cols = " ".join(f"{int(t):{header_fmt}}" for t in tau_windows)
    header = f"  {'dt':>6} | {cols}"
    lines.append(header)
    lines.append("  " + "-" * (len(header) - 2))
    for s in samples:
        row = []
        for k in range(len(tau_windows)):
            pw = s["per_window"][k]
            if key == "dC":
                v = pw["C_d_diag"] - pw["C_d"]
            else:
                v = pw[key]
            if v is None:
                row.append(f"{'nan':{header_fmt}}")
            else:
                row.append(f"{v:{header_fmt}{fmt}}")
        lines.append(f"  {s['dt']:>6} | " + " ".join(row))
    return "\n".join(lines)


def _plateau_summary(samples, tau_windows, key="f"):
    rows = []
    for k, tau in enumerate(tau_windows):
        post_warmup = [s for s in samples if s["dt"] >= 5 * tau]
        if key == "dC":
            f_post = [s["per_window"][k]["C_d_diag"] - s["per_window"][k]["C_d"]
                      for s in post_warmup]
        else:
            f_post = [s["per_window"][k][key] for s in post_warmup
                      if s["per_window"][k][key] is not None]
        rows.append({
            "tau": tau,
            "n_post_warmup": len(post_warmup),
            "v_min_pw": (min(f_post) if f_post else None),
            "v_max_pw": (max(f_post) if f_post else None),
            "v_range_pw": (max(f_post) - min(f_post) if f_post else None),
        })
    return rows


# ─── Main sweep driver ────────────────────────────────────────────────────


def sweep(write_results=True, n_real=256, xdot_kinds=XDOT_KINDS, verbose=True):
    print("=" * 100)
    print(" mpa-brain Sweep G: finer τ grid + ΔC_d / χ_d tableaux")
    print(f"   t_w=500, t_obs=10000, n_real={n_real}, seed=0")
    print(f"   xdot kinds: {list(xdot_kinds)}")
    print(f"   τ_windows = geomspace(3, 1000, 11) = "
          f"{[round(t, 1) for t in TAU_WINDOWS]}")
    print("=" * 100)

    scenarios = ("committed", "suspended", "conflict", "reset")
    results = []
    t0_total = time.time()

    for xdot_kind in xdot_kinds:
        for scen in scenarios:
            t0 = time.time()
            res = run_one_via_iter(
                scenario=scen, xdot_kind=xdot_kind,
                t_w=500, t_obs=10000, tau_windows=TAU_WINDOWS,
                seed=0, n_realizations=n_real,
                record_all_samples=True,
            )
            wall = time.time() - t0
            res["wall_seconds"] = wall
            results.append(res)

            samples = res["all_samples"]
            if not verbose:
                # Single-line summary
                pw = res["last_sample"]["per_window"]
                cells = "  ".join(f"τ={int(w['tau_window']):>4}: f={w['f']:+.3f}"
                                  for w in pw if w['f'] is not None)
                print(f"  {xdot_kind:<22} {scen:<10} "
                      f"[{res['ground_truth_regime']}] "
                      f"dt={res['last_sample']['dt']:>5}  "
                      f"wall={wall:5.1f}s   {cells}")
                continue

            print(f"\n=== xdot={xdot_kind:<22} scenario={scen:<10} "
                  f"gt=[{res['ground_truth_regime']}]   wall={wall:.1f}s ===")
            print(f"\n  f(τ, dt):")
            print(_tableau_str(samples, TAU_WINDOWS, key="f",
                               fmt=".3f", header_fmt=">7"))
            print(f"\n  ΔC_d(τ, dt) = C_d_diag - C_d:")
            print(_tableau_str(samples, TAU_WINDOWS, key="dC",
                               fmt=".2e", header_fmt=">10"))
            print(f"\n  χ_d(τ, dt):")
            print(_tableau_str(samples, TAU_WINDOWS, key="chi_d",
                               fmt=".2e", header_fmt=">10"))
            plat = _plateau_summary(samples, TAU_WINDOWS, key="f")
            print(f"\n  f post-warmup plateau (dt > 5τ):")
            print(f"  {'τ':>7} | {'n_pw':>5} {'f_min':>9} {'f_max':>9} {'range':>9}")
            for p in plat:
                if p["n_post_warmup"] > 0 and p["v_range_pw"] is not None:
                    print(f"  {int(p['tau']):>7} | {p['n_post_warmup']:>5} "
                          f"{p['v_min_pw']:>+9.3f} {p['v_max_pw']:>+9.3f} "
                          f"{p['v_range_pw']:>9.3f}")
                else:
                    print(f"  {int(p['tau']):>7} | {0:>5} "
                          f"{'---':>9} {'---':>9} {'---':>9}")

    total = time.time() - t0_total
    print(f"\nTotal wall: {total:.1f}s")

    # ── Acceptance fingerprint summary (position-relative only) ──
    print("\n" + "=" * 100)
    print(" Acceptance fingerprint - position-relative xdot at last sample (~ tau=1000, dt~10000)")
    print("=" * 100)
    targets = {
        "committed": (0.085, 0.02),
        "suspended": (0.150, 0.02),
        "conflict":  (0.005, 0.02),
        "reset":     (0.226, 0.02),
    }
    print(f"  {'scenario':<10} {'gt':>3}  "
          f"{'f(τ=1000, last dt)':>20}  {'target':>10}  {'within ±2σ':>12}")
    for r in results:
        if r["xdot_kind"] != "position-relative":
            continue
        # Last τ_window is τ=1000; last sample's per_window[-1]
        ls = r["last_sample"]
        if ls is None:
            continue
        f_val = ls["per_window"][-1]["f"]
        tgt, tol = targets[r["scenario"]]
        ok = (f_val is not None) and (abs(f_val - tgt) < 2 * tol)
        ok_str = "OK" if ok else "MISS"
        f_str = f"{f_val:+.4f}" if f_val is not None else "nan"
        print(f"  {r['scenario']:<10} {r['ground_truth_regime']:>3}  "
              f"{f_str:>20}  {tgt:>+10.3f}  {ok_str:>12}")

    if write_results:
        out_dir = Path(__file__).resolve().parent.parent / "docs" / "results"
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_path = out_dir / f"sweep_G_{ts}.json"
        with open(out_path, "w") as fh:
            json.dump({
                "config": {
                    "t_w": 500, "t_obs": 10000,
                    "tau_windows": list(TAU_WINDOWS),
                    "n_realizations": n_real, "seed": 0,
                    "xdot_kinds": list(xdot_kinds),
                    "scenarios": list(scenarios),
                },
                "results": results,
            }, fh, indent=2, default=float)
        print(f"\nWrote {out_path}")

    return results


if __name__ == "__main__":
    n_real = 1024 if "--big" in sys.argv else 256
    quick = "--quick" in sys.argv
    quiet = "--quiet" in sys.argv
    kinds = ("position-relative",) if quick else XDOT_KINDS
    sweep(n_real=n_real, xdot_kinds=kinds, verbose=not quiet)
