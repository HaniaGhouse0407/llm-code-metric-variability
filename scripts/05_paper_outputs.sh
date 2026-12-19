#!/usr/bin/env bash
# Regenerates the paper's tables (LaTeX) and figures (PDF) into paper_outputs/.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv-eval/bin/python
FIG=.venv-fig/bin/python
A=pipeline/analysis
$PY $A/make_tables.py            # plain-text tables -> results/main/TABLES.md
$PY $A/make_latex_tables.py      # paper tables      -> paper_outputs/tables/
$FIG $A/make_figures.py           # fig_rq1_pairwise, fig_rq2_dose, fig_rq3_replication, fig_repro
$FIG $A/make_figures_extra.py     # fig_ecdf
$FIG $A/make_heatmap.py           # fig_rq2_heatmap (run after make_figures_extra)
$FIG $A/make_prompt_figures.py    # fig_prompt_wording, fig_prompt_intent
$FIG $A/make_method_fig.py        # fig_method
$FIG $A/make_example_figure.py paper_outputs/figures/fig_example.pdf   # fig_example (needs pipeline/runs/)
echo "[paper outputs done]"
