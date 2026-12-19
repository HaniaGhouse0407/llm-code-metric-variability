"""Generation: one model, all requested benchmarks x configs, resumable, one vLLM load.

Usage (inside a GPU job):
  python pipeline/gen.py --model qwen25-7b --plan core            # HumanEval+, MBPP+, LCB x {T0.2,T1.0} x 20 reps
  python pipeline/gen.py --model qwen25-7b --plan ext             # extension configs (subset)
  python pipeline/gen.py --model qwen25-7b --plan smoke           # 3 tasks/benchmark, determinism check
  python pipeline/gen.py --model qwen25-7b --plan prompt --variants P1,I1   # prompt-variant factor (pipeline/prompts.py), 20 reps
Outputs: pipeline/runs/<model>/<benchmark>/<config>.jsonl  (append-only, one row per request; resumes by key)
"""
from __future__ import annotations

import argparse, ast, base64, fcntl, hashlib, json, os, pickle, re, sys, time, zlib
from pathlib import Path

import prompts as PV  # prompt-variant factor (pipeline/prompts.py)

ROOT = Path(__file__).resolve().parents[1]
MODELS = {  # key -> (local path, HF repo, pinned revision)
    "qwen25-7b": ("pipeline/models/Qwen2.5-Coder-7B-Instruct", "Qwen/Qwen2.5-Coder-7B-Instruct", "c03e6d358207e414f1eca0bb1891e29f1db0e242"),
    "qwen3-30b": ("pipeline/models/Qwen3-Coder-30B-A3B-Instruct", "Qwen/Qwen3-Coder-30B-A3B-Instruct", "b2cff646eb4bb1d68355c01b18ae02e7cf42d120"),
    "deepseek-v2-lite": ("pipeline/models/DeepSeek-Coder-V2-Lite-Instruct", "deepseek-ai/DeepSeek-Coder-V2-Lite-Instruct", "e434a23f91ba5b4923cf6c9d9a238eb4a08e3a11"),
    "phi4": ("pipeline/models/phi-4", "microsoft/phi-4", "2db69c1c3e91a05d2c64a3185acfbaf36f744e25"),
}
# Decoding configurations. Core = the proposal's design; ext = HumanEval+ extension settings.
CONFIGS = {
    "T0.2": dict(temperature=0.2, top_p=0.8, top_k=20, repetition_penalty=1.1),
    "T1.0": dict(temperature=1.0, top_p=0.8, top_k=20, repetition_penalty=1.1),
    "T0.0": dict(temperature=0.0, top_p=1.0, top_k=-1, repetition_penalty=1.1),   # greedy: engine noise floor
    "T0.6": dict(temperature=0.6, top_p=0.8, top_k=20, repetition_penalty=1.1),
    "U1.0": dict(temperature=1.0, top_p=1.0, top_k=-1, repetition_penalty=1.0),   # unrestricted sampling
}
MAX_NEW_TOKENS, MAX_MODEL_LEN, BASE_SEED = 4096, 8192, 539_202_700
BENCH_OFFSET = {"humanevalplus": 0, "mbppplus": 1_000_000, "lcb": 2_000_000}

# Prompts follow LiveCodeBench's generic template (lcb_runner/prompts/code_generation.py) for all benchmarks.
SYSTEM = ("You are an expert Python programmer. You will be given a question (problem specification) and will "
          "generate a correct Python program that matches the specification and passes all tests.")
LCB_WITH_STARTER = "You will use the following starter code to write the solution to the problem and enclose your code within delimiters."
LCB_NO_STARTER = ("Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). "
                  "Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, "
                  "runs the algorithm and writes output to STDOUT.")


def load_tasks(bench: str) -> list[dict]:
    snap = ROOT / f"pipeline/data/tasks_{bench}.json"   # frozen snapshot (written once with the CPU env)
    if snap.exists():
        return json.loads(snap.read_text())
    if bench in ("humanevalplus", "mbppplus"):
        from evalplus.data import get_human_eval_plus, get_mbpp_plus
        probs = get_human_eval_plus() if bench == "humanevalplus" else get_mbpp_plus()
        out = []
        for i, (tid, p) in enumerate(sorted(probs.items(), key=lambda kv: int(kv[0].split("/")[-1]))):
            if bench == "humanevalplus":
                q = (f"### Question:\nComplete the following Python function so that it satisfies its docstring.\n\n"
                     f"```python\n{p['prompt'].strip()}\n```\n\n"
                     f"### Format: Write the complete function (including the signature and any needed imports) "
                     f"and enclose your code within delimiters.\n\n### Answer: (use the provided format with backticks)\n\n")
            else:
                q = (f"### Question:\n{p['prompt'].strip()}\n\n"
                     f"### Format: Write a self-contained Python solution defining the function `{p['entry_point']}` "
                     f"and enclose your code within delimiters.\n\n### Answer: (use the provided format with backticks)\n\n")
            out.append(dict(task_id=tid, task_index=i, entry_point=p["entry_point"], prompt=q, kind="function"))
        return out
    if bench == "lcb":
        out, i = [], 0
        for f in ["test5.jsonl", "test6.jsonl"]:  # problems released Sep 2024 - Apr 2025
            for line in open(ROOT / "pipeline/data/livecodebench" / f):
                p = json.loads(line)
                q = f"### Question:\n{p['question_content']}\n\n"
                if p["starter_code"]:
                    q += f"### Format: {LCB_WITH_STARTER}\n```python\n{p['starter_code']}\n```\n\n"
                else:
                    q += f"### Format: {LCB_NO_STARTER}\n```python\n# YOUR CODE HERE\n```\n\n"
                q += "### Answer: (use the provided format with backticks)\n\n"
                meta = json.loads(p.get("metadata") or "{}")
                out.append(dict(task_id=p["question_id"], task_index=i, entry_point=meta.get("func_name"), prompt=q,
                                kind="functional" if p["starter_code"] else "stdin", difficulty=p["difficulty"],
                                contest_date=p["contest_date"], platform=p["platform"]))
                i += 1
        return out
    raise ValueError(bench)


FENCE = re.compile(r"```[ \t]*(?:python|py|Python|python3)?[ \t]*\n(.*?)```", re.S)


def extract_code(text: str, entry_point: str | None, kind: str) -> tuple[str, str]:
    """Benchmark-independent rule fixed before the main runs extraction (no repair):
    1) fenced blocks; choose the LAST block that parses and (for function tasks) defines the entry point,
       else the last block that parses; 2) no fence -> whole text if it parses; else empty (invalid)."""
    blocks = [b.strip("\n") for b in FENCE.findall(text)]
    if not blocks and "```" in text:  # unterminated fence (e.g. truncated)
        blocks = [text.split("```", 1)[1].split("\n", 1)[-1]]

    def ok(c):
        try:
            ast.parse(c); return True
        except Exception:  # noqa: BLE001
            return False

    def defines(c):
        return bool(entry_point) and re.search(rf"def\s+{re.escape(entry_point)}\s*\(", c) is not None
    if blocks:
        parsable = [b for b in blocks if ok(b)]
        if entry_point and kind in ("function", "functional"):
            good = [b for b in parsable if defines(b)]
            if good:
                return good[-1], "fence_entry"
        if parsable:
            return parsable[-1], "fence_last_parsable"
        return blocks[-1], "fence_unparsable"
    return (text.strip(), "raw") if ok(text) else ("", "none")


def seed_for(bench: str, task_index: int, rep: int) -> int:
    return BASE_SEED + BENCH_OFFSET[bench] + task_index * 100 + rep


def plan(name: str):
    if name == "core":
        return [(b, c, 20) for b in ("humanevalplus", "mbppplus", "lcb") for c in ("T0.2", "T1.0")]
    if name == "ext":
        return [("humanevalplus", "T0.0", 5), ("humanevalplus", "T0.6", 20), ("humanevalplus", "U1.0", 20)]
    if name == "retrunc":
        return []
    if name == "repro":  # cross-run reproducibility: same seeds as reps 0-1 of the main run, fresh job
        return [(b, c, 2) for b in ("humanevalplus", "mbppplus") for c in ("T0.2", "T1.0")]
    if name == "prompt":  # same tasks, decoding configs, reps and seeds as the core plan; variant chosen by --variants
        return [(b, c, 20) for b in ("humanevalplus", "mbppplus", "lcb") for c in ("T0.2", "T1.0")]
    if name == "prompt_smoke":
        return [(b, c, 2) for b in ("humanevalplus", "mbppplus", "lcb") for c in ("T0.2", "T1.0")]
    if name == "smoke":
        return [(b, c, 2) for b in ("humanevalplus", "mbppplus", "lcb") for c in ("T0.2", "T1.0")]
    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True, choices=MODELS)
    ap.add_argument("--plan", default="core"); ap.add_argument("--chunk", type=int, default=4096)
    ap.add_argument("--gpu-mem", type=float, default=0.90); ap.add_argument("--tp", type=int, default=1)
    ap.add_argument("--pp", type=int, default=1, help="pipeline-parallel GPUs (only passed to vLLM when > 1)")
    ap.add_argument("--variants", default=",".join(PV.NEW_VARIANTS), help="prompt plans only, comma list of pipeline/prompts.py variants")
    a = ap.parse_args()
    path, repo, rev = MODELS[a.model]; mpath = str(ROOT / path)
    import torch
    from transformers import AutoTokenizer
    from vllm import LLM, SamplingParams
    import vllm
    tok = AutoTokenizer.from_pretrained(mpath)
    llm = LLM(model=mpath, dtype="bfloat16", max_model_len=MAX_MODEL_LEN, gpu_memory_utilization=a.gpu_mem,
              trust_remote_code=False, seed=0, tensor_parallel_size=a.tp,
              **({"pipeline_parallel_size": a.pp} if a.pp > 1 else {}))
    env = dict(model_key=a.model, hf_repo=repo, revision=rev, vllm=vllm.__version__, torch=torch.__version__,
               gpu=torch.cuda.get_device_name(0), tp=a.tp, host=os.uname().nodename, **({"pp": a.pp} if a.pp > 1 else {}))
    print("[ENV]", json.dumps(env), flush=True)
    variants = a.variants.split(",") if a.plan.startswith("prompt") else [None]
    assert all(v is None or v in PV.VARIANTS for v in variants), variants
    held, busy = {}, set()  # plan "prompt": one job at a time per (model, variant), via an NFS lock -> several jobs can share the work
    for v, bench, cfg, reps in [(v, b, c, r) for v in variants for b, c, r in plan(a.plan)]:
        if a.plan == "prompt" and v not in held and v not in busy:
            for h in held.values():
                h.close()  # releases the previous variant
            held = {}
            lp = ROOT / f"pipeline/runs_prompt/{a.model}/.{v}.lock"; lp.parent.mkdir(parents=True, exist_ok=True); fh = open(lp, "w")
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB); held[v] = fh; print(f"[VARIANT CLAIMED] {a.model} {v}", flush=True)
            except BlockingIOError:
                fh.close(); busy.add(v); print(f"[VARIANT BUSY] {a.model} {v}: another job is generating it - skipped", flush=True)
        if v in busy:
            continue
        tasks = load_tasks(bench)
        if a.plan in ("smoke", "prompt_smoke"):
            tasks = tasks[:3]
        if a.plan == "repro" and bench == "mbppplus":
            tasks = tasks[:100]
        sub = {"smoke": "_smoke", "repro": "_repro", "prompt": "_prompt", "prompt_smoke": "_prompt_smoke"}.get(a.plan, "")
        name = cfg if v is None else f"{v}__{cfg}"  # config label = file stem (evaluate.py merges on it)
        out = ROOT / f"pipeline/runs{sub}/{a.model}/{bench}/{name}.jsonl"
        msgs = (lambda t: [{"role": "system", "content": SYSTEM}, {"role": "user", "content": t["prompt"]}]) if v is None else \
               (lambda t, v=v, bench=bench: [{"role": r, "content": c} for r, c in zip(("system", "user"), PV.render(v, bench, t))])
        out.parent.mkdir(parents=True, exist_ok=True)
        done = set()
        if out.exists():
            for l in out.read_text().splitlines():
                try:
                    done.add(json.loads(l)["key"])
                except Exception:  # noqa: BLE001 - interrupted last line
                    pass
        todo = [(t, r) for t in tasks for r in range(reps) if f"{t['task_id']}|{r}" not in done]
        print(f"[PLAN] {a.model} {bench} {name}: {len(tasks)} tasks x {reps} reps, todo {len(todo)}", flush=True)
        for s in range(0, len(todo), a.chunk):
            chunk = todo[s:s + a.chunk]; t0 = time.time()
            prompts = [tok.apply_chat_template(msgs(t), tokenize=False, add_generation_prompt=True) for t, _ in chunk]
            sps = [SamplingParams(n=1, max_tokens=MAX_NEW_TOKENS, seed=seed_for(bench, t["task_index"], r), **CONFIGS[cfg])
                   for t, r in chunk]
            res = llm.generate(prompts, sps, use_tqdm=False)
            with open(out, "a") as f:
                for (t, r), p, o in zip(chunk, prompts, res):
                    c = o.outputs[0]; code, how = extract_code(c.text, t.get("entry_point"), t["kind"])
                    f.write(json.dumps(dict(key=f"{t['task_id']}|{r}", model=a.model, benchmark=bench, config=name,
                                            **({"prompt_variant": v, "decoding": cfg} if v else {}),
                                            task_id=t["task_id"], task_index=t["task_index"], rep=r,
                                            seed=seed_for(bench, t["task_index"], r), kind=t["kind"],
                                            entry_point=t.get("entry_point"), difficulty=t.get("difficulty"),
                                            contest_date=t.get("contest_date"),
                                            prompt_sha256=hashlib.sha256(p.encode()).hexdigest(),
                                            raw_text=c.text, code=code, extraction=how,
                                            code_sha256=hashlib.sha256(code.encode()).hexdigest(),
                                            finish_reason=c.finish_reason, n_tokens=len(c.token_ids), **env)) + "\n")
                f.flush(); os.fsync(f.fileno())
            print(f"[CHUNK] {bench} {name} {s + len(chunk)}/{len(todo)} in {time.time() - t0:.0f}s", flush=True)
    if a.plan == "retrunc":  # re-run every length-truncated output with the largest budget the context allows
        snap = {b: {t["task_id"]: t for t in load_tasks(b)} for b in BENCH_OFFSET}
        for f in sorted((ROOT / f"pipeline/runs/{a.model}").glob("*/*.jsonl")):
            bench, cfg = f.parent.name, f.stem
            trunc = [json.loads(l) for l in open(f) if l.strip() and json.loads(l)["finish_reason"] == "length"]
            out = ROOT / f"pipeline/runs_budget_ext/{a.model}/{bench}/{cfg}.jsonl"; out.parent.mkdir(parents=True, exist_ok=True)
            done = {json.loads(l)["key"] for l in open(out)} if out.exists() else set()
            todo = [r for r in trunc if r["key"] not in done]
            print(f"[RETRUNC] {a.model} {bench} {cfg}: truncated {len(trunc)}, todo {len(todo)}", flush=True)
            if not todo:
                continue
            prompts, sps = [], []
            for r in todo:
                t = snap[bench][r["task_id"]]
                p = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": t["prompt"]}],
                                            tokenize=False, add_generation_prompt=True)
                budget = MAX_MODEL_LEN - len(tok(p, add_special_tokens=False)["input_ids"]) - 16
                prompts.append(p); sps.append(SamplingParams(n=1, max_tokens=budget, seed=r["seed"], **CONFIGS[cfg]))
            res = llm.generate(prompts, sps, use_tqdm=False)
            same = 0
            with open(out, "a") as fh:
                for r, p, sp, o in zip(todo, prompts, sps, res):
                    same += o.outputs[0].text.startswith(r["raw_text"])
                    c = o.outputs[0]; t = snap[bench][r["task_id"]]; code, how = extract_code(c.text, t.get("entry_point"), t["kind"])
                    fh.write(json.dumps(dict(r, raw_text=c.text, code=code, extraction=how,
                                             code_sha256=hashlib.sha256(code.encode()).hexdigest(), finish_reason=c.finish_reason,
                                             n_tokens=len(c.token_ids), max_tokens=sp.max_tokens,
                                             prefix_identical=c.text.startswith(r["raw_text"]),
                                             prompt_sha256=hashlib.sha256(p.encode()).hexdigest(), **env)) + "\n")
            print(f"[RETRUNC DONE] {bench} {cfg}: still truncated {sum(o.outputs[0].finish_reason == 'length' for o in res)}/{len(res)}; "
                  f"new output starts with the original 4096-token text: {same}/{len(res)}", flush=True)
    if a.plan == "smoke":  # determinism: regenerate the first 6 HumanEval+ T1.0 requests and compare text
        tasks = load_tasks("humanevalplus")[:3]; chunk = [(t, r) for t in tasks for r in range(2)]
        prompts = [tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": t["prompt"]}],
                                           tokenize=False, add_generation_prompt=True) for t, _ in chunk]
        sps = [SamplingParams(n=1, max_tokens=MAX_NEW_TOKENS, seed=seed_for("humanevalplus", t["task_index"], r), **CONFIGS["T1.0"]) for t, r in chunk]
        again = [o.outputs[0].text for o in llm.generate(prompts, sps, use_tqdm=False)]
        first = {json.loads(l)["key"]: json.loads(l)["raw_text"] for l in open(ROOT / f"pipeline/runs_smoke/{a.model}/humanevalplus/T1.0.jsonl")}
        same = sum(first[f"{t['task_id']}|{r}"] == x for (t, r), x in zip(chunk, again))
        print(f"[DETERMINISM] same-seed rerun identical (different batch composition): {same}/{len(chunk)}", flush=True)
    print("[GEN DONE]", a.model, a.plan, flush=True)


if __name__ == "__main__":
    main()
