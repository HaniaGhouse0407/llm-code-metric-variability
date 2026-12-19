"""Descriptive statistics of the benchmarks (input data) and of the generated programs (measured data), 2026-11-29.
Run with the evaluation environment from the repository root. Writes pipeline/results/descriptives/*.csv, DESCRIPTIVES.txt and two LaTeX tables
(paper_outputs/tables/tab_benchmarks.tex, tab_program_stats.tex).
LiveCodeBench private tests are a base64+zlib-compressed pickle; they are NOT unpickled: the opcode stream is inspected
with pickletools and accepted only if it contains nothing but a single text string."""
import base64, json, pickletools, sys, zlib
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import repeat_lib as L

ROOT = Path(__file__).resolve().parents[2]; OUT = ROOT / "pipeline/results/descriptives"; OUT.mkdir(exist_ok=True)
TAB = ROOT / "paper_outputs/tables"
MODELS = ["qwen25-7b", "qwen3-30b", "deepseek-v2-lite", "phi4"]
BEN = {"humanevalplus": "HumanEval+", "mbppplus": "MBPP+", "lcb": "LiveCodeBench"}


def summ(x):
    x = pd.Series(x, dtype=float).dropna()
    q1, q3 = x.quantile([.25, .75])
    return dict(n=len(x), mean=x.mean(), sd=x.std(ddof=1), median=x.median(), q1=q1, q3=q3, min=x.min(), max=x.max())


def safe_text_pickle(data: bytes) -> str:
    allowed = {"PROTO", "FRAME", "SHORT_BINUNICODE", "BINUNICODE", "BINUNICODE8", "MEMOIZE", "STOP"}
    ops = list(pickletools.genops(data)); names = {op.name for op, _, _ in ops}
    assert names <= allowed, f"unexpected pickle opcodes {names - allowed}"
    strs = [arg for op, arg, _ in ops if "UNICODE" in op.name]
    assert len(strs) == 1
    return strs[0]


rows, sols = [], []
# --- HumanEval+ / MBPP+ (EvalPlus 0.3.1 cached data) ---
from evalplus.data import get_human_eval_plus, get_mbpp_plus
for bench, probs in [("humanevalplus", get_human_eval_plus()), ("mbppplus", get_mbpp_plus())]:
    tasks = {t["task_id"]: t for t in json.load(open(ROOT / f"pipeline/data/tasks_{bench}.json"))}
    assert set(tasks) == set(probs), bench
    for tid, p in probs.items():
        ref = (p["prompt"] + p["canonical_solution"]) if bench == "humanevalplus" else p["canonical_solution"]
        m = L.radon_metrics(ref)
        rows.append(dict(benchmark=bench, task_id=tid, kind="function", prompt_chars=len(tasks[tid]["prompt"]),
                         prompt_words=len(tasks[tid]["prompt"].split()), tests_base=len(p["base_input"]),
                         tests_extra=len(p["plus_input"]), tests_total=len(p["base_input"]) + len(p["plus_input"]),
                         difficulty=None, platform=None, date=None))
        sols.append(dict(benchmark=bench, task_id=tid, **{k: m[k] for k in ("sloc", "cc", "hv", "mi")}))
# --- LiveCodeBench (test5 + test6) ---
tasks = {t["task_id"]: t for t in json.load(open(ROOT / "pipeline/data/tasks_lcb.json"))}
for f in ["test5.jsonl", "test6.jsonl"]:
    for line in open(ROOT / "pipeline/data/livecodebench" / f):
        p = json.loads(line)
        pub = json.loads(p["public_test_cases"])
        priv = json.loads(safe_text_pickle(zlib.decompress(base64.b64decode(p["private_test_cases"]))))
        t = tasks[p["question_id"]]
        rows.append(dict(benchmark="lcb", task_id=p["question_id"], kind=t["kind"], prompt_chars=len(t["prompt"]),
                         prompt_words=len(t["prompt"].split()), tests_base=len(pub), tests_extra=len(priv),
                         tests_total=len(pub) + len(priv), difficulty=p["difficulty"], platform=p["platform"],
                         date=p["contest_date"][:10]))
tasks_df = pd.DataFrame(rows); sol_df = pd.DataFrame(sols)
assert tasks_df.groupby("benchmark").size().to_dict() == {"humanevalplus": 164, "mbppplus": 378, "lcb": 342}
tok = pd.read_csv(OUT / "prompt_tokens.csv")  # written by dataset_tokens.py (Qwen2.5 tokenizer, full chat prompt)
tasks_df = tasks_df.merge(tok, on=["benchmark", "task_id"], how="left"); assert tasks_df.prompt_tokens.notna().all()
tasks_df.to_csv(OUT / "tasks.csv", index=False); sol_df.to_csv(OUT / "reference_solutions.csv", index=False)

# --- generated programs (main study, core settings T0.2/T1.0, valid programs, all four models) ---
gen = pd.concat([pd.read_csv(ROOT / f"pipeline/results/artifacts_{m}.csv", usecols=["model", "benchmark", "config", "task_id", "n_tokens",
                                                                              "sloc", "cc", "hv", "mi", "valid", "correct"],
                             low_memory=False) for m in MODELS])
gen = gen[gen.config.isin(["T0.2", "T1.0"])]; gen["valid"] = gen.valid.astype(bool); gen["correct"] = gen.correct.astype(bool)
assert len(gen) == 4 * 35360

S, prog = [], []
for b in BEN:
    t = tasks_df[tasks_df.benchmark == b]
    S.append(f"== {BEN[b]}: {len(t)} tasks; kinds {t.kind.value_counts().to_dict()}")
    for col in ["prompt_tokens", "prompt_words", "prompt_chars", "tests_base", "tests_extra", "tests_total"]:
        S.append(f"   {col}: " + ", ".join(f"{k}={v:.1f}" for k, v in summ(t[col]).items()))
    if b == "lcb":
        S.append(f"   difficulty {t.difficulty.value_counts().to_dict()}; platform {t.platform.value_counts().to_dict()}; "
                 f"dates {t.date.min()}..{t.date.max()}")
        S.append("   tests_total by difficulty: " + t.groupby("difficulty").tests_total.median().to_dict().__repr__())
    else:
        s = sol_df[sol_df.benchmark == b]
        for col in ["sloc", "cc", "hv", "mi"]:
            S.append(f"   reference {col}: " + ", ".join(f"{k}={v:.1f}" for k, v in summ(s[col]).items()))
    for T in ["T0.2", "T1.0"]:
        g = gen[(gen.benchmark == b) & (gen.config == T)]
        S.append(f"   generated {T}: programs {len(g)}, valid {g.valid.sum()}, correct {g.correct.sum()}")
        for col in ["sloc", "cc", "hv", "mi", "n_tokens"]:
            d = summ(g[g.valid][col]); prog.append(dict(benchmark=b, temp=T, metric=col, **d))
            S.append(f"     {col}: " + ", ".join(f"{k}={v:.1f}" for k, v in d.items()))
prog_df = pd.DataFrame(prog); prog_df.to_csv(OUT / "generated_program_stats.csv", index=False)
(OUT / "DESCRIPTIVES.txt").write_text("\n".join(S) + "\n"); print("\n".join(S))


# --- LaTeX tables ---
from decimal import Decimal, ROUND_HALF_UP
def f0(v): return f"{int(Decimal(str(v)).quantize(Decimal('1'), ROUND_HALF_UP)):,}".replace(",", "{,}")
def f1(v): return f"{v:,.1f}".replace(",", "{,}")
def ms(d, f=f1): return f"{f(d['mean'])} ({f(d['sd'])})"
def miqr(d, f=f0): return f"{f(d['median'])} [{f(d['q1'])}, {f(d['q3'])}]"
def rng(d, f=f0): return f"{f(d['min'])}--{f(d['max'])}"

A = [r"\begin{tabular}{@{}llrrr@{}}", r"\toprule", r"Characteristic & Statistic & HumanEval+ & MBPP+ & LiveCodeBench \\", r"\midrule"]
tb = {b: tasks_df[tasks_df.benchmark == b] for b in BEN}
A.append(r"Tasks & count & " + " & ".join(str(len(tb[b])) for b in BEN) + r" \\")
A.append(r"Language & & Python & Python & Python \\")
A.append(r"Dataset version & & EvalPlus 0.3.1 & EvalPlus 0.3.1 & release v6 \\")
A.append(r"Selection & & all tasks & all tasks & Sep.\ 2024--Apr.\ 2025 \\")
A.append(r"Correctness oracle & & EvalPlus & EvalPlus & LiveCodeBench runner \\")
A.append(r"Task format & function / stdin & " + " & ".join(
    f"{(tb[b].kind != 'stdin').sum()} / {(tb[b].kind == 'stdin').sum()}" for b in BEN) + r" \\")
for col, lab in [("prompt_tokens", "Prompt length (tokens)"), ("tests_total", "Test cases per task")]:
    d = {b: summ(tb[b][col]) for b in BEN}
    A.append(lab + r" & mean (SD) & " + " & ".join(ms(d[b]) for b in BEN) + r" \\")
    A.append(r" & median [IQR] & " + " & ".join(miqr(d[b]) for b in BEN) + r" \\")
    A.append(r" & min--max & " + " & ".join(rng(d[b]) for b in BEN) + r" \\")
A.append(r"Test split & base / extended & " + " & ".join(
    f"{f0(tb[b].tests_base.sum())} / {f0(tb[b].tests_extra.sum())}" for b in ["humanevalplus", "mbppplus"]) + r" & -- \\")
A.append(r" & public / private & -- & -- & " + f"{f0(tb['lcb'].tests_base.sum())} / {f0(tb['lcb'].tests_extra.sum())}" + r" \\")
dc = tb["lcb"].difficulty.value_counts(); pc = tb["lcb"].platform.value_counts()
A.append(r"Difficulty & easy / medium / hard & -- & -- & " + f"{dc.get('easy', 0)} / {dc.get('medium', 0)} / {dc.get('hard', 0)}" + r" \\")
A.append(r"Platform & " + " / ".join(p.capitalize() if p != "atcoder" else "AtCoder" for p in pc.index).replace("Leetcode", "LeetCode").replace("Codeforces", "Codeforces")
         + r" & -- & -- & " + " / ".join(str(v) for v in pc.values) + r" \\")
A.append(r"Release period & & -- & -- & " + f"{tb['lcb'].date.min()} to {tb['lcb'].date.max()}" + r" \\")
for col, lab in [("sloc", "Reference SLOC"), ("cc", "Reference CC")]:
    d = {b: summ(sol_df[sol_df.benchmark == b][col]) for b in ["humanevalplus", "mbppplus"]}
    A.append(lab + r" & median [IQR] & " + " & ".join(miqr(d[b], f1) for b in d) + r" & -- \\")
A += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_benchmarks.tex").write_text("\n".join(A) + "\n")

Bt = [r"\begin{tabular}{@{}llrrrrrr@{}}", r"\toprule",
      r" & & \multicolumn{3}{c}{$T{=}0.2$} & \multicolumn{3}{c}{$T{=}1.0$} \\", r"\cmidrule(lr){3-5} \cmidrule(lr){6-8}",
      r"Benchmark & Metric & mean (SD) & median [IQR] & min--max & mean (SD) & median [IQR] & min--max \\", r"\midrule"]
ML = {"sloc": "SLOC", "cc": "CC", "hv": "HV", "mi": "MI", "n_tokens": "Output tokens"}
for b in BEN:
    for i, col in enumerate(ML):
        cells = []
        for T in ["T0.2", "T1.0"]:
            d = prog_df[(prog_df.benchmark == b) & (prog_df.temp == T) & (prog_df.metric == col)].iloc[0]
            fm = f0 if col == "n_tokens" else f1
            cells += [ms(d, fm), miqr(d, fm), rng(d, fm)]
        Bt.append((BEN[b] if i == 0 else "") + f" & {ML[col]} & " + " & ".join(cells) + r" \\")
    if b != "lcb":
        Bt.append(r"\midrule")
Bt += [r"\bottomrule", r"\end{tabular}"]
(TAB / "tab_program_stats.tex").write_text("\n".join(Bt) + "\n")
print("[DESCRIPTIVES DONE]")
