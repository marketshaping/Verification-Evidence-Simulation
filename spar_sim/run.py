"""Run everything and write one results folder.

    python -m spar_sim.run --out results/eighth_run       # full run, about 2 minutes
    python -m spar_sim.run --quick                       # smoke test, writes results/scratch/

The default output folder, results/scratch/, is ignored by git, so a test run
never overwrites a committed result. Name a folder with --out to keep a run.

Outputs
  headline.csv           fine needed per instrument at its normal checking rate (main + scenarios)
  fig1_fine_needed.png   fine needed against checking rate
  fig2_meter_noise.png   small cheating left by meter error
  fig3_few_vs_many.png   few large vs many small developers under a flat fine cap
  sensitivity.csv, fig4_sensitivity.png   which unknown matters most
  regime.csv, fig5_regime.png            combined regime: route choice vs multiplied catch rates
  regime_instruments.csv, regime_sensitivity.csv, fig6_weakest_link.png   which instrument to improve
  size.csv, fig7_size.png                fine needed against the size of a hidden run
  split_cost.csv, fig8_split_cost.png    fine needed against the cost of each extra hidden site
  summary.csv, sweep.csv, fig_evasion_vs_audit_rate.png   one shared audit rate (as in runs 1 and 2)
  manifest.json, inputs/ what produced this folder
"""

from __future__ import annotations

import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np

from . import analysis, plots
from . import regime as reg
from .checks import check_all
from .manifest import write_manifest
from .model import simulate
from .params import load_instruments, load_policy, load_policy_ranges, load_regime

ROOT = Path(__file__).resolve().parent.parent
N_VALUES = (4, 200)
SPLIT_COSTS = (0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.10, 0.15, 0.20, 0.30)
SPLIT_SIZES = (3000, 10000, 30000)
RHO_GRID = np.round(np.concatenate([np.arange(0.02, 0.3, 0.02), np.arange(0.3, 1.01, 0.05)]), 3)


def q(x: np.ndarray, pct: float) -> float:
    x = x[~np.isnan(x)]
    return float(np.percentile(x, pct)) if len(x) else float("nan")


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


def shared_rate_sweep(instruments, policy, worlds, seed):
    """One audit rate for all instruments, swept 0.02 to 1. Same seeds as runs 1 and 2."""
    caps = {"none": np.inf, "flat": policy["penalty_cap_flat"]}
    rho_ref = policy["reference_audit_probability"]
    report_rhos = sorted({rho_ref, 0.5, 1.0})
    summary_rows, sweep_rows = [], []
    for i, inst in enumerate(instruments):
        # Same parameter draws for every N, cap and audit rate (common random numbers).
        draws = inst.draw(np.random.default_rng([seed, i]), worlds)
        for n in N_VALUES:
            for cap_name, cap in caps.items():
                for j, rho in enumerate(sorted(set(RHO_GRID) | set(report_rhos))):
                    m = simulate(draws, inst.margin, n, rho, policy, cap, np.random.default_rng([seed, i, n, j]))
                    sweep_rows.append({
                        "instrument_id": inst.instrument_id, "N": n, "cap": cap_name, "rho": rho,
                        "evaded_p10": q(m["evaded_share"], 10), "evaded_p50": q(m["evaded_share"], 50),
                        "evaded_p90": q(m["evaded_share"], 90), "evaded_mean": float(np.nanmean(m["evaded_share"])),
                    })
                    if any(np.isclose(rho, r) for r in report_rhos):
                        ud = m["undetected_share"]
                        summary_rows.append({
                            "instrument_id": inst.instrument_id, "instrument": inst.name, "margin": inst.margin,
                            "N": n, "cap": cap_name, "rho": rho, "audits_per_year": rho * n,
                            "rho_needed_p10": q(m["rho_needed_no_cap"], 10),
                            "rho_needed_p50": q(m["rho_needed_no_cap"], 50),
                            "rho_needed_p90": q(m["rho_needed_no_cap"], 90),
                            "evaded_mean": float(np.nanmean(m["evaded_share"])),
                            "evaded_p50": q(m["evaded_share"], 50),
                            "evaded_p90": q(m["evaded_share"], 90),
                            "undetected_mean": float(np.nanmean(ud)),
                            "undetected_p90": q(ud, 90),
                            "p_undetected_over_10pct": float(np.nanmean(ud[~np.isnan(ud)] > 0.10)),
                            "evading_compute_share_mean": float(np.mean(m["evading_compute_share"])),
                            "median_firm_underreport_p50": q(m["median_firm_underreport"], 50),
                            "worlds": worlds,
                        })
    # Smallest audit rate at which, on average, less than 5% is hidden.
    for r in summary_rows:
        sel = sorted((x for x in sweep_rows if x["instrument_id"] == r["instrument_id"] and x["N"] == r["N"] and x["cap"] == r["cap"]),
                     key=lambda x: x["rho"])
        ok = [x["rho"] for x in sel if x["evaded_mean"] < 0.05]
        r["rho_for_under_5pct_hidden"] = min(ok) if ok else "above 1"
    return summary_rows, sweep_rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "scratch")
    ap.add_argument("--worlds", type=int, default=2000, help="parameter draws per cell")
    ap.add_argument("--seed", type=int, default=20261014)
    ap.add_argument("--scenarios", default="main,worst_case", help="comma-separated; 'main' = no scenario file")
    ap.add_argument("--quick", action="store_true", help="few draws, for a smoke test")
    args = ap.parse_args(argv)
    if args.quick:
        args.worlds = 100
    t0 = time.time()

    errors = check_all()
    if errors:
        print("\n".join("ERROR " + e for e in errors))
        sys.exit("Fix the input files first (python -m spar_sim.checks).")
    args.out.mkdir(parents=True, exist_ok=True)

    policy = load_policy()
    policy_ranges = load_policy_ranges()
    instruments = load_instruments()
    scenarios = [s.strip() for s in args.scenarios.split(",") if s.strip()]

    # 1. Shared audit-rate sweep (comparable with runs 1 and 2).
    summary_rows, sweep_rows = shared_rate_sweep(instruments, policy, args.worlds, args.seed)
    write_csv(args.out / "summary.csv", summary_rows)
    write_csv(args.out / "sweep.csv", sweep_rows)
    plots.plot_sweep(sweep_rows, instruments, policy["reference_audit_probability"],
                     args.out / "fig_evasion_vs_audit_rate.png", run_label=args.out.name.replace("_", " ").capitalize())

    # 2. Headline: fine needed at each instrument's normal checking rate.
    head_rows, curves, natural = [], {}, {}
    rhos = np.geomspace(0.05, 1, 60)
    for k, scen in enumerate(scenarios):
        insts = load_instruments(scenario=None if scen == "main" else scen)
        curves[scen], natural[scen] = {}, {}
        for i, inst in enumerate(insts):
            draws = inst.draw(np.random.default_rng([args.seed, 100 + k, i]), args.worlds)
            head_rows.append(analysis.headline(inst, draws, policy, 200, [args.seed, 200 + k, i], scen))
            c = analysis.fine_curve(draws, rhos)
            c.update(rho=rhos, name=inst.name)
            if np.any(draws["collusion_share"] > 0):
                c["captured"] = analysis.fine_curve(draws, rhos, draws["collusion_multiplier"])
            curves[scen][inst.instrument_id] = c
            natural[scen][inst.instrument_id] = float(np.median(draws["natural_audit_rate"]))
    write_csv(args.out / "headline.csv", head_rows)
    plots.plot_fine_needed(curves, natural, args.out / "fig1_fine_needed.png",
                           policy["penalty_slope"] / policy["permit_price"])

    # 3. Meter error.
    metering = next(i for i in instruments if not i.is_binary)
    sigmas = np.linspace(0.001, 0.05, 50)
    noise = {f"false alarms {fa:.0%}": analysis.noise_curve(metering, policy, sigmas, fa, seed=args.seed)
             for fa in (0.01, 0.03)}
    write_csv(args.out / "meter_noise.csv",
              [{"meter_error": s, **{k: v[j] for k, v in noise.items()}} for j, s in enumerate(sigmas)])
    band = (metering.ranges["noise_sd"].low, metering.ranges["noise_sd"].high)
    plots.plot_noise(sigmas, noise, band, args.out / "fig2_meter_noise.png")

    # 4. Few vs many under a flat cap (binary instrument, so the effect is clean).
    sat = next(i for i in instruments if i.instrument_id == "CI-05")
    plots.plot_few_vs_many(sweep_rows, sat.instrument_id, sat.name, args.out / "fig3_few_vs_many.png")

    # 5. Sensitivity.
    sens_rows = []
    for i, inst in enumerate(instruments):
        sens_rows += analysis.sensitivity(inst, policy, policy_ranges, max(2 * args.worlds, 400), 200, [args.seed, 300, i])
    write_csv(args.out / "sensitivity.csv", sens_rows)
    plots.plot_sensitivity(sens_rows, instruments, args.out / "fig4_sensitivity.png")

    # 6. Combined regime: the cheater picks one route past all the checks.
    reg_head, reg_inst, reg_sens = [], [], []
    for k, scen in enumerate(scenarios):
        sc = None if scen == "main" else scen
        insts = {i.instrument_id: i for i in load_instruments(scenario=sc)}
        regime_ranges = load_regime(sc)
        statuses = {k2: r.status for k2, r in regime_ranges.items()}
        statuses.update(verifier_catch=insts["CI-02b"].ranges["detection_max"].status,
                        verifier_rate=insts["CI-02b"].ranges["natural_audit_rate"].status,
                        meter_rate=insts["CI-03+04"].ranges["natural_audit_rate"].status,
                        satellite_catch="scenario", satellite_rate=insts["CI-05"].ranges["natural_audit_rate"].status)
        for j, lenient in enumerate((False, True)):
            x = reg.draw_inputs(insts, regime_ranges, np.random.default_rng([args.seed, 400 + k, j]), args.worlds, lenient)
            h, inst_rows = reg.summarise(x, scen, "lenient" if lenient else "honest",
                                         policy["penalty_slope"] / policy["permit_price"])
            reg_head += h
            reg_inst += inst_rows
            if not lenient:
                reg_sens += reg.sensitivity(x, scen, statuses)
    write_csv(args.out / "regime.csv", reg_head)
    write_csv(args.out / "regime_instruments.csv", reg_inst)
    write_csv(args.out / "regime_sensitivity.csv", reg_sens)
    plots.plot_regime(reg_head, args.out / "fig5_regime.png", policy["penalty_slope"] / policy["permit_price"], args.worlds)
    plots.plot_weakest_link(reg_head, reg_inst, reg.ROUTE_LABELS, args.out / "fig6_weakest_link.png", worlds=args.worlds)

    # 7. Run size: satellite detection and hidden-site cost depend on how big the run is.
    gpu_grid = np.round(np.geomspace(1e3, 1e6, 31))
    size_rows = []
    for k, scen in enumerate(scenarios):
        sc = None if scen == "main" else scen
        insts = {i.instrument_id: i for i in load_instruments(scenario=sc)}
        x = reg.draw_inputs(insts, load_regime(sc), np.random.default_rng([args.seed, 500 + k]), args.worlds)
        size_rows += reg.size_curve(x, gpu_grid, scen, "honest")
    for row in size_rows:
        row["days_to_1e26_flop"] = float(reg.days_to_threshold(row["gpus"]))
    write_csv(args.out / "size.csv", size_rows)
    rr = load_regime()
    pc = lambda r: f"{100 * r.low:g}–{100 * r.high:g}%"
    plots.plot_size(size_rows, reg.days_to_threshold, args.out / "fig7_size.png",
                    policy["penalty_slope"] / policy["permit_price"], args.worlds,
                    site_text=f"imagery finds half of sites at {rr['site_p50_mw'].low:g}–{rr['site_p50_mw'].high:g} MW",
                    split_text=pc(rr["split_cost_per_site"]),
                    max_sites=int(rr["max_sites"].central) if "max_sites" in rr else None)

    # 8. Cost of splitting a run (added for the seventh run): the same worlds as step 7,
    # with only the cost of each extra site fixed at each value, so any agreed range can be read off.
    split_rows = []
    for k, scen in enumerate(scenarios):
        sc = None if scen == "main" else scen
        insts = {i.instrument_id: i for i in load_instruments(scenario=sc)}
        x = reg.draw_inputs(insts, load_regime(sc), np.random.default_rng([args.seed, 500 + k]), args.worlds)
        for c in SPLIT_COSTS:
            xc = dict(x, split_cost_per_site=np.full(args.worlds, c))
            for g in SPLIT_SIZES:
                r = reg.fine_needed_by_size(xc, float(g))
                split_rows.append({"scenario": scen, "verifier": "honest", "split_cost_per_site": c, "gpus": g,
                                   "fine_needed_p10": reg.pct(r["need"], 10), "fine_needed_p50": reg.pct(r["need"], 50),
                                   "fine_needed_p90": reg.pct(r["need"], 90),
                                   "sites_chosen_p50": float(np.median(r["sites"])),
                                   "share_hidden_route_sets_fine": float(np.mean(r["hidden_sets_fine"]))})
    write_csv(args.out / "split_cost.csv", split_rows)
    plots.plot_split_cost(split_rows, args.out / "fig8_split_cost.png",
                          policy["penalty_slope"] / policy["permit_price"], args.worlds,
                          max_sites=int(rr["max_sites"].central) if "max_sites" in rr else None)

    write_manifest(args.out, vars(args), {"runtime_seconds": round(time.time() - t0, 1)})
    print(f"Wrote results to {args.out} in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
