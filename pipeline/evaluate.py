"""Evaluation (CPU). Subcommands, all per model:
  metrics  - Radon 6.0.1 + Lizard + docstring/structure keys for every artifact (no code execution)
  evalplus - HumanEval+/MBPP+ correctness with frozen evalplus 0.3.1 (EXECUTES generated code)
  lcb      - LiveCodeBench correctness with the official lcb_runner (EXECUTES generated code)
  table    - merge everything into pipeline/results/artifacts_<model>.csv for analysis
"""
from __future__ import annotations

import argparse, glob, hashlib, json, os, subprocess, sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline/analysis"))
RES = ROOT / "pipeline/results"; RES.mkdir(parents=True, exist_ok=True)
SFX = lambda: "" if SRC == "runs" else "_" + SRC.replace("runs_", "")


SRC = "runs"  # or "runs_budget_ext" (set by --source)


def load(f):
    """Rows of one run file; a line left half-written by a killed job is skipped and reported (its key was regenerated)."""
    out = []
    for i, l in enumerate(open(f)):
        if l.strip():
            try:
                out.append(json.loads(l))
            except json.JSONDecodeError:
                print(f"[SKIP CORRUPT LINE] {f}:{i + 1}", flush=True)
    return out


def runs(model: str, bench: str | None = None):
    pat = ROOT / f"pipeline/{SRC}/{model}/{bench or '*'}/*.jsonl"
    for f in sorted(glob.glob(str(pat))):
        yield from load(f)


def cmd_metrics(model):
    import repeat_lib as L
    rows = []
    for r in runs(model):
        m = L.radon_metrics(r["code"]) if r["code"].strip() else dict(sloc=None, cc=None, hv=None, mi=None, metric_error="empty")
        rows.append(dict(key=r["key"], benchmark=r["benchmark"], config=r["config"], **m, **L.lizard_metrics(r["code"]),
                         docstring=L.has_docstring(r["code"]),
                         structure_sha=hashlib.sha256(L.structural_key(r["code"]).encode()).hexdigest()))
    pd.DataFrame(rows).to_csv(RES / f"metrics{SFX()}_{model}.csv", index=False); print("[METRICS]", model, len(rows))


def cmd_evalplus(model, parallel):
    out = []
    for bench, ds in [("humanevalplus", "humaneval"), ("mbppplus", "mbpp")]:
        for f in sorted(glob.glob(str(ROOT / f"pipeline/{SRC}/{model}/{bench}/*.jsonl"))):
            rows = load(f)
            rows.sort(key=lambda r: (r["task_index"], r["rep"]))
            d = ROOT / f"pipeline/eval{SFX()}/{model}/{bench}"; d.mkdir(parents=True, exist_ok=True)
            cfg = Path(f).stem; sp = d / f"{cfg}.jsonl"
            with open(sp, "w") as fh:
                for r in rows:
                    fh.write(json.dumps({"task_id": r["task_id"], "solution": r["code"]}) + "\n")
            rp = d / f"{cfg}_eval_results.json"
            if not rp.exists():
                subprocess.run([sys.executable, "-m", "evalplus.evaluate", "--dataset", ds, "--samples", str(sp),
                                "--parallel", str(parallel)], check=True)
            ev = json.load(open(rp))["eval"]; pos = {}
            for r in rows:
                i = pos.get(r["task_id"], 0); pos[r["task_id"]] = i + 1; e = ev[r["task_id"]][i]
                assert hashlib.sha256(e["solution"].encode()).hexdigest() == r["code_sha256"], f"order mismatch {r['key']}"
                out.append(dict(key=r["key"], benchmark=bench, config=cfg, base_status=e["base_status"],
                                plus_status=e["plus_status"], correct=(e["base_status"] == "pass" and e["plus_status"] == "pass")))
    pd.DataFrame(out).to_csv(RES / f"correct_evalplus{SFX()}_{model}.csv", index=False); print("[EVALPLUS]", model, len(out))


def cmd_lcb(model, parallel, timeout):
    sys.path.insert(0, str(ROOT / "pipeline/LiveCodeBench"))
    from lcb_runner.benchmarks.code_generation import CodeGenerationProblem
    from lcb_runner.evaluation.compute_code_generation_metrics import evaluate_generations
    probs = {}
    for f in ["test5.jsonl", "test6.jsonl"]:
        for l in open(ROOT / "pipeline/data/livecodebench" / f):
            p = CodeGenerationProblem(**json.loads(l)); probs[p.question_id] = p
    out = []
    for f in sorted(glob.glob(str(ROOT / f"pipeline/{SRC}/{model}/lcb/*.jsonl"))):
        cfg = Path(f).stem; cache = ROOT / f"pipeline/eval{SFX()}/{model}/lcb/{cfg}_results.json"; cache.parent.mkdir(parents=True, exist_ok=True)
        rows = load(f)
        by = {}
        for r in rows:
            by.setdefault(r["task_id"], []).append(r)
        qids = sorted(by)
        if cache.exists():
            res = json.load(open(cache))
        else:
            samples = [probs[q].get_evaluation_sample() for q in qids]
            gens = [[r["code"] for r in sorted(by[q], key=lambda r: r["rep"])] for q in qids]
            raw, meta = evaluate_generations(samples, gens, debug=False, num_process_evaluate=parallel, timeout=timeout)
            # raw[i] = one list per generation with per-test outcomes (True, False, or negative error codes)
            res = {qids[i]: [[bool(x is True) for x in g] for g in raw[i]] for i in range(len(qids))}
            json.dump(res, open(cache, "w"))
            json.dump({qids[i]: [m.get("error_code") if isinstance(m, dict) else None for m in meta[i]] for i in range(len(qids))},
                      open(cache.with_name(cache.stem + "_errorcodes.json"), "w"))
        for q in qids:
            for r, g in zip(sorted(by[q], key=lambda r: r["rep"]), res[q]):
                out.append(dict(key=r["key"], benchmark="lcb", config=cfg, tests=len(g), tests_passed=int(sum(g)),
                                correct=bool(len(g) > 0 and all(g))))
    pd.DataFrame(out).to_csv(RES / f"correct_lcb{SFX()}_{model}.csv", index=False); print("[LCB]", model, len(out))


def cmd_table(model):
    base = pd.DataFrame([{k: r.get(k) for k in ("key", "model", "benchmark", "config", "task_id", "task_index", "rep", "seed", "kind",
                                               "difficulty", "contest_date", "extraction", "finish_reason", "n_tokens", "code_sha256", "gpu")}
                         for r in runs(model)])
    met = pd.read_csv(RES / f"metrics{SFX()}_{model}.csv")
    cor = pd.concat([pd.read_csv(p) for p in [RES / f"correct_evalplus{SFX()}_{model}.csv", RES / f"correct_lcb{SFX()}_{model}.csv"] if p.exists()])
    t = base.merge(met, on=["key", "benchmark", "config"], how="left").merge(cor[["key", "benchmark", "config", "correct"]],
                                                                             on=["key", "benchmark", "config"], how="left")
    t["valid"] = t.metric_error.isna(); t["correct"] = t.correct.fillna(False).astype(bool)
    t.to_csv(RES / f"artifacts{SFX()}_{model}.csv", index=False); print("[TABLE]", model, len(t), "valid", int(t.valid.sum()), "correct", int(t.correct.sum()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd", choices=["metrics", "evalplus", "lcb", "table"])
    ap.add_argument("--model", required=True); ap.add_argument("--parallel", type=int, default=16); ap.add_argument("--timeout", type=int, default=6); ap.add_argument("--source", default="runs", choices=["runs", "runs_budget_ext", "runs_prompt", "runs_prompt_smoke"])
    a = ap.parse_args(); SRC = a.source
    {"metrics": lambda: cmd_metrics(a.model), "evalplus": lambda: cmd_evalplus(a.model, a.parallel),
     "lcb": lambda: cmd_lcb(a.model, a.parallel, a.timeout), "table": lambda: cmd_table(a.model)}[a.cmd]()
