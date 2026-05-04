"""Tiny-budget smoke test for mpa_brain_packs.measurements.multi_window_fdr_iter.

Verifies the streaming primitive yields the expected event types and
per_window shape on each of the four scenarios. Not a physics test.

Run:
    python H:/mpa-brain/experiments/smoke.py
    python H:/mpa-brain/experiments/smoke.py --json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

# Force UTF-8 stdout so any non-ASCII glyphs render on Windows consoles
# (default cp1252 cannot encode tau / Delta / chi).
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# Allow running as a script from anywhere
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mpa_brain_packs.measurements import multi_window_fdr_iter  # noqa: E402


def smoke(json_out: bool = False, xdot_kind: str = "position-relative"):
    counts: dict[str, dict[str, int]] = {}
    last_sample: dict[str, dict] = {}
    for scen in ("committed", "suspended", "conflict", "reset"):
        counts[scen] = {}
        last = None
        for ev in multi_window_fdr_iter(
            scenario=scen,
            t_w=20,
            t_obs=120,
            tau_windows=(3.0, 10.0, 30.0),
            seed=0,
            n_realizations=4,
            progress_every=40,
            n_sample_times=8,
            xdot_kind=xdot_kind,
        ):
            counts[scen][ev["type"]] = counts[scen].get(ev["type"], 0) + 1
            if ev["type"] == "sample":
                last = ev
        last_sample[scen] = last

    if json_out:
        print(json.dumps({
            "xdot_kind": xdot_kind,
            "counts": counts,
            "last_sample_pwins": {
                scen: (s["per_window"] if s else None)
                for scen, s in last_sample.items()
            },
        }, default=float, indent=2))
        return counts, last_sample

    print("=" * 70)
    print(f" mpa-brain smoke   xdot_kind = {xdot_kind}")
    print("=" * 70)
    for scen, c in counts.items():
        print(f"  {scen:<10}  events: {c}")
        s = last_sample[scen]
        if s is None:
            print("              (no sample emitted)")
            continue
        print(f"              gt regime: [{s['substrate']['ground_truth_regime']}]  "
              f"t={s['t']}  dt={s['dt']}  n_real={s['n_realizations']}")
        print(f"              C={s['C']:+.4f}  chi={s['chi']:+.4f}  "
              f"energy={s['substrate']['energy_mean']:+.4f}")
        for w in s["per_window"]:
            f = w.get("f")
            f_str = f"{f:+.3f}" if f is not None and math.isfinite(f) else "  nan"
            print(f"              tau={w['tau_window']:>5.1f}  "
                  f"C_d={w['C_d']:+.4e}  C_d_diag={w['C_d_diag']:+.4e}  "
                  f"chi_d={w['chi_d']:+.3f}  d_norm={w['d_norm']:.3e}  "
                  f"f={f_str}")
    print("=" * 70)
    return counts, last_sample


if __name__ == "__main__":
    smoke(json_out="--json" in sys.argv)
