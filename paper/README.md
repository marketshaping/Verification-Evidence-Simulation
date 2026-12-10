# Midterm report (Overleaf)

`main.tex` is the midterm report as submitted on 2 November 2026; its figures were built from `results/sixth_run`, and its evidence and route tables are drawn in LaTeX inside it.

For the final report, `make_paper_figs.py` builds `figures/regime.pdf`, `size.pdf` and `split.pdf` from `results/eighth_run` (`split.pdf` also draws the seventh run for comparison), and `final/simulation.tex` is the Simulation section to paste into the shared Overleaf project.

```bash
cd paper
python make_paper_figs.py         # figures/regime.pdf, size.pdf, split.pdf
python poster/make_poster_fig.py  # poster figure
```

All figures use `style.py`: Latin Modern (the paper font), black and grey with one navy and one dark-red accent, error bars with caps. Edit the text in Overleaf, but rebuild figures here so they stay tied to a results folder.
