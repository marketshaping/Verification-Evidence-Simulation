# Eighth run: limits on splitting a hidden run (9 December 2026)

**Status: still mostly guesses.** This run makes the two changes agreed for the eighth run. Both are team decisions, not evidence. To rerun: `python -m spar_sim.run --out results/eighth_run`.

## What changed

| Input | Seventh run | Eighth run | From |
|---|---|---|---|
| Most hidden sites one run can be split across | 64 (a code constant) | **4**, fixed | Agreed for the eighth run (Joel's email after the 2 Dec call) |
| Cost of each extra hidden site | 3–15% of the gain | **1–15%** | Same email |

Nothing else changed. The four-site limit uses no random draws, so every other input keeps its seventh-run values. Only `size.csv` and `split_cost.csv` change. Every other output file is identical to the seventh run, apart from the instrument names updated to match the codebook.

**Rows in the codebook.** Rows finished by Fri 4 Dec go into the run:

- **CI-01**, cloud reporting (Sidar, 29 Nov): not modelled. See "CI-01" below.
- **CI-08**, chip tracking: no rows yet.
- **Joon's second AN-05 row** is dated 8 Dec, after the cutoff, so it goes into the evidence table only. It wouldn't have changed any input anyway:
  - Its size figures for ships (over 80% found above 60 m, under 40% below) give no reason to change the 1–2 steepness range.
  - The model uses no other figure from it.
  - Its punishment range (from none, North Korea, to 25 of 27 vessels, Spain) is relevant to the assumption that every caught developer is punished. It is a reason to keep reporting that assumption, not a new input.

## Result: the agreed changes barely move the results

With the AN-05 detection curve from the seventh run, cheaters already used a single site in most draws. So limiting them to four sites changes little.

Fine needed (median), honest verifier (Figure 7, `size.csv`):

| Hidden run | Time to 10²⁶ FLOP | Main ranges, seventh → eighth | Worst case, seventh → eighth |
|---|---|---|---|
| 1,000 GPUs | 8 years | 7.9× → 8.0× | 11.5× → 11.5× |
| 3,000 GPUs | 2.7 years | 3.73× → 3.76× | 7.8× → 7.8× |
| 10,000 GPUs | 10 months | 2.2× → 2.2× | 5.2× → 5.2× |
| 30,000 GPUs or more | 3 months or less | 2.0× → 2.0× | 4.5× → 4.5× |

- **A 5× fine still stops hidden runs from about 2,100 GPUs** (main ranges) and about 12,000 GPUs (worst case).
- **The median cheater uses one site** at every size.
- **The small rise at 1,000–3,000 GPUs comes from the lower 1% floor**, not the cap. With the cap alone, results are identical to the seventh run.

## Where the four-site limit does matter: if splitting is nearly free

Figure 8 (`split_cost.csv`), fine needed at exactly 3,000 GPUs (median):

| Cost of each extra site | 0% | 1% | 2% | 3% | 5% or more |
|---|---|---|---|---|---|
| Main ranges, no limit (seventh run) | 8.3× | 5.3× | 4.6× | 4.3× | 4.0× or less |
| Main ranges, at most 4 sites | **4.8×** | 4.6× | 4.4× | 4.3× | same |
| Worst case, no limit (seventh run) | 11.5× | 8.9× | 8.4× | 8.2× | 8.0× or less |
| Worst case, at most 4 sites | **9.0×** | 8.6× | 8.4× | 8.2× | same |

Above about 3% per site the limit makes no difference, because cheaters don't split that much anyway. Below it, the limit does the work the splitting cost used to do. In the seventh run, nearly free splitting brought small runs back to 8× (main) or 11× (worst case). With at most four sites, they need 5× or 9×.

**What this means:** the four-site limit is now the input that protects the "small runs" result against cheap splitting. It is a team decision, not evidence. If low-communication training (DiLoCo-style) lets a run use many more sites at little cost, the seventh run's figures apply instead. The report should say so in one sentence.

## CI-01: coded, but not added

Sidar's CI-01 row puts cloud reporting's worst-case catch rate at 0–6%. It also notes that training in the developer's own data centre is outside what providers report. In the model, a hidden run uses a hidden site with diverted chips, so CI-01 doesn't see it. Adding it there would contradict the row.

A side check (`scratch`, not in the results) asked how much CI-01 could change things if it were, too generously, counted as an extra check on every route at 0–6%. At 3,000 GPUs the fine needed would fall from 3.8× to 3.3× (main ranges) and from 7.8× to 5.8× (worst case). Even that generous version leaves small runs the hardest to deter.

Modelling CI-01 properly would mean a fourth route: renting cloud compute under a false name or a shell company, where CI-01 is the main check. That is a modelling decision for the team, not something to slip into the final run.

## Limits

- Both changes are agreed assumptions, not coded evidence.
- The rest of the limits listed for the seventh run still apply: the ships in AN-05 weren't hiding, the 3–10 MW midpoint is a guess, and sites are treated as independent for imagery.

## For the report

1. **Simulation section:** `paper/final/simulation.tex` is updated to the eighth run. Changed: the opening (the two agreed inputs), 3.7× to 3.8× at 3,000 GPUs, the CI-01/CI-08 sentence, the splitting paragraph and the captions. The regime and verifier numbers are the same.
2. **Figures:** `paper/figures/regime.pdf` (unchanged), `size.pdf`, `split.pdf`. The new split figure shows the seventh run in grey, so the effect of the four-site limit is visible.
3. **Conclusion (Vir):** the midterm's "2 to 14 times" still holds and can stay:
   - 2.0× is the combined regime with route choice (main ranges);
   - 14× is the same regime without satellite imagery.

   If it should also cover the size of the hidden run, add: from 2.0× for large runs to about 8× for 1,000-GPU runs (11.5× in the worst case).
