# Verification-Evidence-Simulation

Simulation track for SPAR Fall 2026, *Verification Evidence for Compute Governance*. It takes the evidence coded in the codebook and works out how big a fine must be, at each instrument's normal checking rate, for honest compute reporting to pay. It extends Christoph, *Risk-Weighted Compute Permit Markets under Imperfect Monitoring* (SSRN 6361077).

**Most inputs are still guesses. Don't cite the outputs as findings.** Each input is labelled `evidence`, `analogue` or `scenario`; see `docs/MODEL.md`.

## Run

```bash
make setup                   # once: creates .venv and installs packages
source .venv/bin/activate
make test                    # checks the input files, then runs the tests
make run RUN=eighth_run      # full run into results/eighth_run/ (about 3 minutes)
make quick                   # smoke test into results/scratch/ (ignored by git)
```

Without `make`: `python -m spar_sim.checks`, `python -m pytest -q`, `python -m spar_sim.run --out results/eighth_run`.

Every results folder holds a `manifest.json` (command, seed, code commit, package versions, input fingerprints) and a copy of the inputs, so any number can be traced back and rerun. Tests also run on GitHub on every push.

## Latest results

- `results/eighth_run/RESULTS.md` (9 Dec): at most four hidden sites per run, 1–15% of the gain per extra site. Only the run-size results change, and barely.
- `results/seventh_run/RESULTS.md` (25 Nov): first coded analogue inputs (AN-02 recheck rate, AN-05 detection-by-size shape) and the cost of splitting a run.
- `results/sixth_run/RESULTS.md` (21 Oct): CI-02 split into CI-02a (framework compliance) and CI-02b (compute reconciliation).
- `results/fifth_run/RESULTS.md` (20 Oct): run size. Small, slow runs are the hard ones to deter.
- `results/fourth_run/RESULTS.md` (20 Oct): the combined regime, where a cheater picks one route past all the checks. Also everything from the third run, unchanged.
- `results/third_run/RESULTS.md` (20 Oct): fine needed by instrument, worst case, meter error, few vs many developers, and which unknowns matter most.

## Layout

| Path | |
|---|---|
| `data/placeholder_ranges.csv` | Instrument inputs. One row per instrument × parameter: `low,central,high`, `status`, `source` |
| `data/scenarios/` | Files that override some rows, e.g. `worst_case.csv` |
| `data/policy_scenarios.csv` | Permit price, fine, flat cap, total compute |
| `data/regime.csv` | Inputs of the combined regime: route costs, tamper detection, meter catch rate |
| `data/policy_ranges.csv` | Ranges for the fine and chance of punishment, used in the sensitivity analysis |
| `spar_sim/model.py` | The model |
| `spar_sim/analysis.py` | Headline table, meter-error curve, sensitivity analysis |
| `spar_sim/regime.py` | Combined regime: routes, fine needed, weakest link |
| `spar_sim/run.py` | Runs everything into one results folder |
| `spar_sim/checks.py` | Input-file checks |
| `spar_sim/plots.py` | Figures |
| `tests/` | Tests (25) |
| `results/` | One folder per run; earlier runs are kept for comparison |
| `docs/MODEL.md` | How the model works and what it leaves out |
| `docs/ADDING_EVIDENCE.md` | How to turn a coded row into inputs |
| `docs/DECISIONS.md` | Every modelling choice, why it was made, and what would change it |
| `docs/index.html` | Interactive playground |
| `paper/` | Midterm report source, the scripts that draw its figures, and the poster figure (`paper/poster/`) |
| `baseline/` | The original model, kept for reference |
| `CHANGELOG.md` | What changed, run by run |

## Licence

- **Code and documentation:** MIT, see `LICENSE`.
- **Coded evidence:** the input files in `data/`, and the copies of them in `results/*/inputs/`, are CC BY 4.0, see `data/LICENSE`. You can reuse them if you give credit, link to the licence and say what you changed.
- **Not covered:** the report text and figures in `paper/`. The scripts there are MIT.

To give credit, cite "Verification-Evidence-Simulation authors, SPAR Fall 2026" and link to https://github.com/marketshaping/Verification-Evidence-Simulation.

## Save changes to GitHub

Run these from this folder, never from your home folder:

```bash
git add .
git commit -m "what changed"
git push
```
