# Manual audit of 36 programs

**Sample.** `pipeline/analysis/audit_sample.py` draws 36 valid programs (fixed random seed) in three strata of 12:

| Stratum | Why |
|---|---|
| MBPP+ programs where Radon CC ≠ Lizard CCN | explain tool disagreements |
| LiveCodeBench programs with Lizard CCN = 0 | standard-input scripts (code outside functions) |
| Random HumanEval+ programs (all decoding settings) | general check of extraction and metrics |

The full sample (IDs A01–A36, with the program text, the extraction mode, and the Radon and Lizard values) is in
[`pipeline/results/main/AUDIT_SAMPLE.md`](../pipeline/results/main/AUDIT_SAMPLE.md).

**Procedure.** For each program we checked by reading the model answer and the extracted code:
1. whether the extraction rule selected the intended solution code;
2. whether the metric values are plausible for that code;
3. what causes any Radon/Lizard difference.

**Findings** (as reported in the paper):

| # | Finding | Example(s) | Follow-up analysis |
|---|---|---|---|
| 1 | The extraction rule selected the intended code in **all 36** programs. | all | – |
| 2 | All Radon/Lizard disagreements are explained by tool definitions. Lizard computes complexity only inside functions, so standard-input scripts receive CCN = 0. Radon also counts module-level decisions, including appended test assertions. | LCB stratum; A01 (appended `assert`) | `extra_code_check.py`, `solution_only.py` → `results/main/extra_module_level_code.csv`, `extra_solution_only_*.csv` |
| 3 | Radon's total complexity **excludes nested functions** (closures). | A10, A35 | `nested_cc_check.py` → `results/main/extra_nested_cc.csv` (8–15% of HumanEval+ and up to 6% of MBPP+ programs; +3.1–5.4 CC when present) |
| 4 | Radon's Halstead implementation counts only arithmetic, comparison and Boolean operators, so some non-trivial programs get **HV = 0**. | A36 | reported as a construct-validity limitation |
| 5 | Lizard NLOC counts docstring lines, Radon SLOC does not. | – | – |

The audit was a qualitative check by the authors. The individual verdicts were recorded as the summary above, not as a
per-program table.
