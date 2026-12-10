# Changelog

## Eighth run, 9 December 2026
- **Splitting a hidden run, as agreed for the eighth run:** at most four sites (new fixed `max_sites` row in `data/regime.csv`; was a code constant of 64) and 1–15% of the gain for each extra site (was 3–15%). The cap uses no random draws, so every other input keeps its seventh-run values.
- Only `size.csv` and `split_cost.csv` change. Every other output reproduces the seventh run exactly (instrument names aside, see below).
- Figures 7 and 8 state the cap; Figure 8 has a new title. `paper/make_paper_figs.py` now reads `results/eighth_run`; `split.pdf` also shows the seventh run (no cap) in grey.
- `paper/final/simulation.tex` updated to the eighth run, with CI-01 and CI-08 noted.
- Rows in the 4 Dec codebook: CI-01 (Sidar, 29 Nov) is noted but not modelled (see RESULTS.md). No CI-08 rows yet. Joon's second AN-05 row is dated 8 Dec, after the cutoff, so it goes into the evidence table only.
- **Tests:** 28, up from 25.

## Since the seventh run
- **Codebook names.** CI-02a is now "Framework-compliance verifier" and CI-02b "Compute-declaration verifier" in the input files and docs, as in the codebook (was "Third-party verifiers: framework compliance / compute reconciliation"). Names are labels only: no numbers change. Earlier results folders keep the old names.
- **Paper figures from the seventh run.** `paper/make_paper_figs.py` now reads `results/seventh_run` and adds `split.pdf` (fine needed by splitting cost at 3,000 GPUs). New `paper/final/simulation.tex`: the Simulation section for the final report.

## Seventh run, 25 November 2026
- **First inputs from coded analogue rows.** AN-02 (Joon): a public recheck of 1.3% of verified reports a year, new `recheck_rate` rows for CI-02a and CI-02b. It applies only when the verifier is lenient, and is fixed so it uses no random draws. AN-05 (Vir): satellite detection steepness 1.0/1.5/2.0, was 1.5/2.0/3.0.
- **Cost of each extra hidden site** raised to 3–15% (was 1–8%), as agreed on 18 Nov; the range is a placeholder until agreed with Vir.
- **New output:** `split_cost.csv` and Figure 8, the fine needed across splitting costs from 0% to 30% per site.
- Figure 7's footnote now reads its ranges from the input file.
- Honest-verifier results and the size-free combined regime reproduce the sixth run exactly.
- **Tests:** 25, up from 22. One old test used a site that is no longer large enough under a steepness of 1; it now uses a larger one.

## Sixth run, 21 October 2026
- **CI-02 split** into CI-02a (framework compliance, Sidar; risk-class margin) and CI-02b (compute reconciliation, Joon; compute margin). CI-02b is the verifier in the combined regime. Both start from the old CI-02 inputs; CI-02a's catch rate is now marked a guess.
- Everything from the fifth run reproduces exactly. CI-02b was added last so other instruments keep their random draws.
- Figure 1 notes when two instruments' lines coincide.
- Poster figure for the Technical AI Governance Forum: `paper/poster/`.

## Fifth run, 20 October 2026

**Model**
- Run size: the cheater can split a hidden run across up to 64 sites. Imagery detection rises with site power (half at 3–10 MW), and each extra site costs 1–8% of the gain. Four new rows in `data/regime.csv`.
- Run size is shown alongside the time needed to reach 10²⁶ FLOP.

**Outputs:** `size.csv` and Figure 7. Everything from the fourth run is reproduced exactly.

**Docs:** new `docs/DECISIONS.md`, a log of every modelling choice with its reason and what would change it. The playground has a new step for the combined regime.

**Tests:** 22, up from 18.

## Fourth run, 20 October 2026

**Model**
- New: the combined regime (`spar_sim/regime.py`, `data/regime.csv`). The verifier, attested metering and satellite imagery work together, and a cheater picks one of three routes past them: under-report on monitored chips, defeat attestation and then under-report, or use a hidden site. The fine has to deter the cheapest route.
- Compared with multiplying catch rates, and with each instrument perfected or removed.
- Two worst-case rows added (meter catch rate, tamper detection). Scenario files now ignore rows for instruments that aren't in the file they modify.

**Outputs**
- `regime.csv`, `regime_instruments.csv`, `regime_sensitivity.csv`, Figure 5 (multiplied vs route choice) and Figure 6 (weakest link).
- Everything from the third run is reproduced exactly.

**Tests:** 18, up from 14. They include a check that route choice never needs a smaller fine than multiplication, and a check of the route formula against direct simulation.

## Third run, 20 October 2026

**Model**
- Each instrument has its own normal checking rate (`natural_audit_rate`): verifiers yearly, satellites about yearly, metering yearly if telemetry streams (lower if inspectors sample).
- New input: chance a caught developer is actually punished (`sanction_probability`, 1 in the main runs).
- Audit rate, fine and chance of punishment can now differ across parameter draws, which the sensitivity analysis needs.
- Scenario files (`data/scenarios/`) override listed rows only. First one: `worst_case.csv`.

**Outputs**
- `headline.csv` and Figure 1: fine needed per instrument at its normal checking rate.
- Figure 2: hidden compute against meter error. Figure 3: few vs many developers under a flat cap. Figure 4: which unknowns matter most.

**Good practice**
- Input-file checks run before every run and in the tests.
- Every run writes `manifest.json` and copies its inputs.
- `run.py` writes to `results/scratch/` (ignored by git) unless `--out` is given, so test runs can't overwrite kept results.
- Version ranges in `requirements.txt`, exact versions in `requirements-lock.txt`, `Makefile`, tests on GitHub on every push. 14 tests (was 6).
- Docs: `docs/MODEL.md`, `docs/ADDING_EVIDENCE.md`.

**Reproducibility check.** With the same seed, `summary.csv` and `sweep.csv` in `third_run` match `second_run` exactly. The new inputs are drawn after the old ones, so they don't shift earlier draws.

## Second run, 18 October 2026
First inputs from coded rows: CI-02 catch rate (tax analogue), CI-03+04 meter error and false alarms (AN-04). See `results/second_run/RESULTS.md`.

## First run, 13 October 2026
Placeholder ranges; few vs many developers; flat cap. See `results/first_run/RESULTS.md`.
