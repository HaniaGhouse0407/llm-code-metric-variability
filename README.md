# Software Metric Variability Across Repeated LLM Code Generations

Replication package for the study **"Software Metric Variability Across Repeated LLM Code Generations: A Controlled
Experiment on Temperature and Prompt Variations"** (Hania Ghouse and Maseerah, SWE 539, KFUPM).

The package contains everything needed to repeat every run in the study: the code, the exact prompts, seeds and model
versions, the pinned software, all 948,880 generated programs with their metric values and correctness results, and the
scripts that produce every table and figure of the paper.

---

## 1. The study in one paragraph

Four open code LLMs answered 884 Python tasks (HumanEval+, MBPP+, LiveCodeBench) **20 times each** with the same prompt.
Four metrics were measured on every program with Radon: SLOC, cyclomatic complexity (CC), Halstead Volume (HV) and
Maintainability Index (MI). The study asks:
- **RQ1:** Do the metrics stay the same across repeated generations?
- **RQ2:** Does temperature (0.2 vs 1.0) change how much they vary?
- **RQ3:** Can a study that keeps only one generation per task reach the same conclusion?

An exploratory **prompt study** repeats the design with three paraphrased prompts and two instruction prompts
(concise, maintainable).

| Part | Programs |
|---|---|
| Main study (4 models x 884 tasks x T0.2/T1.0 x 20, plus HumanEval+ extension settings) | 170,960 |
| Prompt study (4 models x 884 tasks x 5 variants x 2 temperatures x 20) | 707,200 |
| Hardware-matched re-generation of the original prompt (2 models) | 70,720 |
| **Total** | **948,880** |

Additional runs: smoke tests, a cross-run reproducibility re-run, and re-generation of truncated outputs with a larger
token budget.

**Key results (paper abstract).** The share of tasks with varying SLOC was 47–92% at T=0.2 and 81–99% at T=1.0.
Higher temperature increased dispersion in all 48 primary model–benchmark–metric comparisons. Simulated
one-generation studies disagreed in direction on 36–44% of tasks. Prompt wording explained a median 43% / 35% / 15% of
within-task variance on HumanEval+ / MBPP+ / LiveCodeBench at T=0.2. Re-runs with identical seeds reproduced metric values
for 62–94% of programs.

---

## 2. What is included

| Requirement | Where |
|---|---|
| Complete experimental source code | [`pipeline/gen.py`](pipeline/gen.py) (generation), [`pipeline/evaluate.py`](pipeline/evaluate.py) (metrics + tests), [`pipeline/prompts.py`](pipeline/prompts.py) (prompt variants) |
| Exact model configurations, prompts and random seeds | Section 5 below; [`pipeline/gen.py`](pipeline/gen.py) (`MODELS`, `CONFIGS`, `seed_for`); [`docs/PROMPTS.md`](docs/PROMPTS.md); frozen task snapshots in [`pipeline/data/`](pipeline/data/) |
| Generated programs, metric measurements and correctness results | GitHub Release **[v1.0](../../releases/tag/v1.0)** (Section 6); summaries in [`pipeline/results/`](pipeline/results/) |
| Statistical analysis and figure-generation scripts | [`pipeline/analysis/`](pipeline/analysis/), run by [`scripts/04_analyze.sh`](scripts/04_analyze.sh) and [`scripts/05_paper_outputs.sh`](scripts/05_paper_outputs.sh) |
| Pinned software dependencies | [`requirements/`](requirements/) (exact versions), pinned model and dataset revisions in [`scripts/01_download.sh`](scripts/01_download.sh) |
| Step-by-step replication instructions | Section 4 below |
| External storage for large datasets | GitHub Release **[v1.0](../../releases/tag/v1.0)** assets with SHA-256 checksums (Section 6) |
| Paper tables and figures | [`paper_outputs/`](paper_outputs/) |

---

## 3. Repository layout

```
llm-code-metric-variability/
├── README.md
├── requirements/            pinned Python packages (generation.txt, evaluation.txt, figures.txt)
├── scripts/                 the replication steps, run in order (00 → 05)
│   ├── 00_setup.sh            create environments, fetch the LiveCodeBench runner (pinned commit)
│   ├── 01_download.sh         download models + LiveCodeBench problems (pinned revisions), verify task snapshots
│   ├── 02_generate.sh         generate all programs (GPU)
│   ├── 03_evaluate.sh         metrics + correctness tests (executes generated code: use a sandbox)
│   ├── 04_analyze.sh          all statistics
│   ├── 05_paper_outputs.sh    all paper tables and figures
│   ├── get_data.sh            download the released study data (no GPU needed)
│   └── verify_tasks.py        checks the task snapshots against the SHA-256 hashes of the study
├── pipeline/
│   ├── gen.py                 generation (vLLM): models, decoding settings, seeds, run plans
│   ├── prompts.py             prompt variants P0–P3, I1, I2
│   ├── evaluate.py            Radon/Lizard metrics, EvalPlus and LiveCodeBench tests, per-program table
│   ├── data/                  frozen task snapshots (HumanEval+, MBPP+; LiveCodeBench is rebuilt by 01_download.sh)
│   ├── analysis/              statistics, tables and figures (one script per output, see Section 7)
│   └── results/               summary results behind every number in the paper
│       ├── main/                RQ1–RQ3, reproducibility, data quality, sensitivity analyses
│       ├── prompt/              prompt study
│       └── descriptives/        dataset and program descriptive statistics
├── paper_outputs/
│   ├── tables/                LaTeX tables as used in the paper
│   └── figures/               PDF figures as used in the paper
└── docs/PROMPTS.md          the exact text of every prompt
```

After `get_data.sh` (or a full re-run) the folders `pipeline/runs*/`, `pipeline/eval*/` and the per-program tables
`pipeline/results/*.csv` appear as well.

---

## 4. How to replicate

There are two paths. **Path A** reproduces every statistic, table and figure from the released data on a normal computer
(no GPU). **Path B** repeats the whole experiment from scratch.

Requirements: Linux, Python 3.12 (and 3.13 for the figures), git, about 10 GB of free disk for Path A and about
200 GB for Path B (models plus outputs).

### Path A: re-analyse the released data (no GPU)

```bash
git clone https://github.com/HaniaGhouse0407/llm-code-metric-variability.git
cd llm-code-metric-variability
NO_GPU=1 bash scripts/00_setup.sh   # CPU environments only
bash scripts/get_data.sh            # downloads + checks + unpacks all study data (≈ 0.5 GB compressed)
bash scripts/04_analyze.sh          # recomputes all statistics into pipeline/results/
bash scripts/05_paper_outputs.sh    # recreates all tables and figures into paper_outputs/
```

Then compare with the committed versions, e.g. `git diff --stat`. Two descriptive steps need the downloads of
`01_download.sh` (the Qwen2.5 tokenizer and the LiveCodeBench files); without them `04_analyze.sh` skips these two steps
and keeps their outputs, which are already included in `pipeline/results/descriptives/`.

### Path B: full re-run (GPU)

```bash
bash scripts/00_setup.sh            # environments + LiveCodeBench runner (commit 28fef95e)
bash scripts/01_download.sh         # 4 models + LiveCodeBench problems at pinned revisions; task snapshot check must print OK x3
bash scripts/02_generate.sh         # all generations (resumable); QWEN3_TP=2 to split Qwen3-Coder-30B over two GPUs
bash scripts/03_evaluate.sh         # metrics + tests; EXECUTES model-generated code → run inside a sandbox/container
bash scripts/04_analyze.sh
bash scripts/05_paper_outputs.sh
```

GPU memory, roughly: Qwen2.5-Coder-7B fits in 24 GB, DeepSeek-Coder-V2-Lite and Phi-4 in 48 GB, Qwen3-Coder-30B-A3B in
80 GB, or 2 × 48 GB with tensor parallelism.

Every generation run is resumable: `gen.py` appends one JSON line per request and skips requests that already exist.
Single runs can be started by hand, for example:

```bash
.venv-gen/bin/python pipeline/gen.py --model qwen25-7b --plan core
.venv-gen/bin/python pipeline/gen.py --model phi4 --plan prompt --variants I1,I2
.venv-eval/bin/python pipeline/evaluate.py metrics --model qwen25-7b --source runs
```

| Plan (`--plan`) | What it generates | Output folder |
|---|---|---|
| `smoke` | 3 tasks per benchmark, T0.2/T1.0, 2 reps | `runs_smoke/` |
| `core` | 884 tasks × {T0.2, T1.0} × 20 reps (RQ1–RQ3) | `runs/` |
| `ext` | HumanEval+: greedy T0.0 × 5, T0.6 × 20, unrestricted U1.0 × 20 | `runs/` |
| `repro` | same seeds as reps 0–1 in a fresh run (HumanEval+, first 100 MBPP+ tasks) | `runs_repro/` |
| `retrunc` | re-generates every length-truncated output with the largest budget the context allows | `runs_budget_ext/` |
| `prompt_smoke` | prompt variants on 3 tasks per benchmark | `runs_prompt_smoke/` |
| `prompt --variants …` | prompt study: same tasks, settings, reps and seeds as `core` | `runs_prompt/` |

---

## 5. Exact experimental configuration

**Models** (Hugging Face, bfloat16, pinned revisions):

| Key | Model | Revision |
|---|---|---|
| `qwen25-7b` | Qwen/Qwen2.5-Coder-7B-Instruct | `c03e6d358207e414f1eca0bb1891e29f1db0e242` |
| `qwen3-30b` | Qwen/Qwen3-Coder-30B-A3B-Instruct | `b2cff646eb4bb1d68355c01b18ae02e7cf42d120` |
| `deepseek-v2-lite` | deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct | `e434a23f91ba5b4923cf6c9d9a238eb4a08e3a11` |
| `phi4` | microsoft/phi-4 | `2db69c1c3e91a05d2c64a3185acfbaf36f744e25` |

**Benchmarks:** HumanEval+ (164 tasks) and MBPP+ (378 tasks) from EvalPlus 0.3.1; LiveCodeBench `test5.jsonl` +
`test6.jsonl` (342 tasks, released Sep 2024 – Apr 2025) from `livecodebench/code_generation_lite` at revision
`0fe84c3912ea0c4d4a78037083943e8f0c4dd505`. Tests were run with the official LiveCodeBench runner at commit
`28fef95ea8c9f7a547c8329f2cd3d32b92c1fa24`. The frozen task snapshots must match these SHA-256 hashes (checked by
`scripts/verify_tasks.py`):

| Snapshot | SHA-256 (canonical JSON) |
|---|---|
| `tasks_humanevalplus.json` | `37355542407499eb556f4844fde3317252bf67c7c9ead1f57d25dd0e6f9f73e5` |
| `tasks_mbppplus.json` | `7fc1cc434da14bf7fff873e47c5b3b98de217abb062adbe4732a1baa2dfb04e6` |
| `tasks_lcb.json` (rebuilt locally, not redistributed) | `1106ecf1ca61bdbc93974507c95d1d06f50e194c80b8e267f5d6b2389e0b4441` |

**Decoding settings** (vLLM 0.11.0; max 4,096 new tokens; context 8,192; one sample per request):

| Setting | temperature | top_p | top_k | repetition_penalty | Used in |
|---|---|---|---|---|---|
| T0.2 | 0.2 | 0.8 | 20 | 1.1 | main + prompt study |
| T1.0 | 1.0 | 0.8 | 20 | 1.1 | main + prompt study |
| T0.0 | 0.0 (greedy) | 1.0 | – | 1.1 | HumanEval+ extension |
| T0.6 | 0.6 | 0.8 | 20 | 1.1 | HumanEval+ extension |
| U1.0 | 1.0 | 1.0 | – | 1.0 | HumanEval+ extension (unrestricted) |

**Seeds.** Every request has its own seed:
`seed = 539,202,700 + benchmark offset (HumanEval+ 0, MBPP+ 1,000,000, LiveCodeBench 2,000,000) + task_index × 100 + rep`.
The same task and repetition get the same seed in every setting and prompt variant. The seed is stored in every
output row.

**Prompts.** The LiveCodeBench generic template is used for all benchmarks (original prompt P0). P1–P3 are paraphrases;
I1 asks for concise code and I2 for maintainable code. The full text is in [`docs/PROMPTS.md`](docs/PROMPTS.md), the
code in [`pipeline/prompts.py`](pipeline/prompts.py). Every output row stores the SHA-256 of the exact rendered prompt.

**Code extraction** (fixed before the main runs, no repair): take the last fenced code block that parses and defines the
entry point, otherwise the last block that parses; with no fence, take the whole text if it parses, otherwise the
program is invalid (`extract_code` in `gen.py`).

**Metrics:** Radon 6.0.1 (SLOC, total CC, Halstead Volume, MI); Lizard 1.17.31 was used as a second tool for the
tool-agreement check. **Correctness:** EvalPlus 0.3.1 base + plus tests (HumanEval+, MBPP+); LiveCodeBench public +
private tests.

**Software:** see [`requirements/`](requirements/). Generation used vLLM 0.11.0, PyTorch 2.8.0 (CUDA 12.8),
transformers 4.57.6 and huggingface_hub 0.36.2 on Python 3.12. Evaluation and statistics used Python 3.12 with
`requirements/evaluation.txt`. Figures used Python 3.13 with `requirements/figures.txt`.

---

## 6. Released data (GitHub Release v1.0)

The large files are attached to the release **[v1.0](../../releases/tag/v1.0)** and are downloaded by `scripts/get_data.sh`.
The script also checks them against `SHA256SUMS.txt`.

| File | Contents |
|---|---|
| `generations_main_study.tar` | `pipeline/runs/` (main study), `runs_repro/`, `runs_budget_ext/`, `runs_smoke/`, `runs_prompt_smoke/` |
| `generations_prompt_study_<model>.tar` (×4) | `pipeline/runs_prompt/<model>/`: prompt study (and the P0 re-generation for the two Qwen models) |
| `per_program_results.tar.gz` | `pipeline/results/*.csv`: one row per program with metrics, validity and correctness (input to all analyses) |
| `evaluation_outputs.tar.gz` | `pipeline/eval*/`: raw EvalPlus and LiveCodeBench test outputs |

**Generated programs** (`*.jsonl.gz`, one JSON object per generation) have these fields: `key`, `model`, `benchmark`,
`config`, `prompt_variant`/`decoding` (prompt study), `task_id`, `task_index`, `rep`, `seed`, `kind`, `entry_point`,
`prompt_sha256`, `raw_text` (full model answer), `code` (extracted program), `extraction`, `code_sha256`,
`finish_reason`, `n_tokens`, plus the model revision, software versions and GPU model. The machine host name was removed
before release.

**Per-program tables** (`artifacts_<model>.csv`, `artifacts_prompt_<model>.csv`) hold one row per program with
`sloc`, `cc`, `hv`, `mi`, `valid`, `correct` and the generation keys. The `metrics_*` and `correct_*` files are the
inputs that `evaluate.py table` merges into them.

---

## 7. Where each paper result comes from

| Paper item | Script (`pipeline/analysis/`) | Result file(s) |
|---|---|---|
| Benchmark and program descriptives (tab_benchmarks, tab_program_stats) | `dataset_tokens.py`, `dataset_descriptives.py` | `results/descriptives/` |
| Prompt table (tab_prompts) | written by hand from `docs/PROMPTS.md` | – |
| Filtering and data quality (tab_filter, tab_data_quality) | `main_analysis.py`, `extras.py` → `make_latex_tables.py` | `results/main/data_quality.csv`, `extra_filter_counts.csv` |
| RQ1 (tab_rq1, fig_rq1_pairwise, fig_ecdf) | `main_analysis.py`, `extras.py` → `make_latex_tables.py`, `make_figures.py`, `make_figures_extra.py` | `results/main/rq1_*.csv`, `extra_pairwise.csv` |
| RQ2 (tab_rq2, fig_rq2_dose, fig_rq2_heatmap, p-values in the text) | `main_analysis.py`, `dose_first5.py` → `make_figures.py`, `make_heatmap.py` | `results/main/rq2_*.csv` (BH-adjusted p-values: `wilcoxon_p_bh`, `mcnemar_p_bh`) |
| RQ3 (tab_rq3_dev, tab_rq3_flip, fig_rq3_replication) | `main_analysis.py` → `make_latex_tables.py`, `make_figures.py` | `results/main/rq3_dev_*.csv`, `rq3_flips.csv` |
| Reproducibility (tab_repro, fig_repro) | `repro_compare.py` | `results/main/repro_*.csv` |
| Sensitivity (tab_sensitivity) | `extras.py`, `solution_only.py`, `nested_cc_check.py`, `extra_code_check.py` | `results/main/extra_*.csv`, `*_SUMMARY.txt` |
| Variance components, tool agreement | `main_analysis.py` | `results/main/varcomp_*.csv`, `tool_agreement.csv` |
| Manual audit sample | `audit_sample.py` | `results/main/AUDIT_SAMPLE.md` |
| Prompt study (fig_prompt_wording, fig_prompt_intent) | `prompt_analysis.py` → `make_prompt_figures.py` | `results/prompt/` |
| Method overview and motivating example (fig_method, fig_example) | `make_method_fig.py`, `make_example_figure.py` | – |

Shared statistical functions (bootstrap intervals, Wilcoxon/McNemar tests, Benjamini–Hochberg correction) are in
`repeat_lib.py`. `results/main/SUMMARY.txt`, `TABLES.md` and `prompt/PROMPT_SUMMARY.txt` are plain-text overviews.
`results/main/rq3_flips_heldout_SUPERSEDED.csv` comes from an earlier version of the RQ3 analysis. It is still
written by `main_analysis.py` but **is not used in the paper**; the paper uses `rq3_flips.csv`.

---

## 8. Notes on reproducibility

- **Same seed does not mean the same output.** vLLM sampling is seeded, but GPU kernels, batching and hardware can still
  change the generated text. The study measures this directly (`repro` plan: 62–94% of programs reproduced identical
  metric values). A full re-run will therefore give statistically similar results, not byte-identical programs. Use
  Path A for exact numbers.
- **Hardware.** The main study and the prompt study ran on different NVIDIA GPU types, which is why the original prompt
  P0 was re-generated for the two Qwen models on the prompt-study hardware (the `--variants P0` runs). The GPU model of
  each generation is stored in its output row.
- **Untrusted code.** `03_evaluate.sh` runs programs written by the models. Run it in an isolated container or VM.
- **LiveCodeBench data** is not redistributed. `01_download.sh` downloads it from the pinned dataset revision and rebuilds
  the identical task snapshot (verified by hash).

---

## 9. Citation and license

If you use this package, please cite it (see [`CITATION.cff`](CITATION.cff)):

> Hania Ghouse and Maseerah. *Software Metric Variability Across Repeated LLM Code Generations: A Controlled Experiment
> on Temperature and Prompt Variations.* SWE 539 term project, King Fahd University of Petroleum and Minerals, 2026.

The code is released under the MIT License, and the generated data and results under CC BY 4.0 (see [`LICENSE`](LICENSE)). The
benchmarks (EvalPlus, LiveCodeBench) and the models keep their own licenses.
