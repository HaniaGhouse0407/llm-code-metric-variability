"""Prompt-variant factor (prompt-sensitivity experiment, 2026-11-15).

Every variant carries the same task content verbatim (HumanEval+ function stub, MBPP+ problem text with its example
assert, LiveCodeBench problem statement and starter code). Only the instruction wording around it changes.
  P0  original LiveCodeBench-style prompt (the main study; already generated in pipeline/runs)
  P1  paraphrase, lexical: same layout and sections, different words
  P2  paraphrase, plain prose: no section headers, instruction before the problem
  P3  paraphrase, structured: labelled blocks and a bullet list of requirements, problem first
  I1  intent "concise": P0 plus one style sentence
  I2  intent "maintainable": P0 plus one style sentence
Task content is parsed back out of the frozen P0 prompts (pipeline/data/tasks_<bench>.json); parse() is checked by
re-rendering P0 and requiring byte equality for every task (check()).
"""
from __future__ import annotations

import re

SYSTEM = {
    "P0": ("You are an expert Python programmer. You will be given a question (problem specification) and will "
           "generate a correct Python program that matches the specification and passes all tests."),
    "P1": ("You are a skilled Python developer. You will receive a programming problem and must write a correct "
           "Python program that meets the specification and passes every test."),
    "P2": ("You are an experienced software engineer who writes Python. Given a problem description, you write a "
           "Python program that solves it correctly and passes all of its tests."),
    "P3": "Role: expert Python programmer.\nGoal: write a correct Python program that satisfies the given problem specification and passes all tests.",
}
SYSTEM["I1"] = SYSTEM["I2"] = SYSTEM["P0"]
STYLE = {
    "I1": "Keep the solution as short and concise as possible while keeping it correct.",
    "I2": ("Write clean, readable and maintainable code that follows good software-engineering practice "
           "(for example, clear names and a simple structure)."),
}
VARIANTS = ["P0", "P1", "P2", "P3", "I1", "I2"]
NEW_VARIANTS = ["P1", "P2", "P3", "I1", "I2"]

LCB_WITH_STARTER = "You will use the following starter code to write the solution to the problem and enclose your code within delimiters."
LCB_NO_STARTER = ("Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). "
                  "Enclose your code within delimiters as follows. Ensure that when the python program runs, it reads the inputs, "
                  "runs the algorithm and writes output to STDOUT.")
ANSWER = "### Answer: (use the provided format with backticks)\n\n"
FENCE = "```python\n{}\n```"


def parse(bench: str, task: dict) -> dict:
    """Recover the verbatim task content from the frozen P0 prompt."""
    q = task["prompt"]
    if bench == "humanevalplus":
        m = re.fullmatch(r"### Question:\nComplete the following Python function so that it satisfies its docstring\.\n\n"
                         r"```python\n(.*)\n```\n\n### Format: .*", q, re.S)
        return dict(stub=m.group(1))
    if bench == "mbppplus":
        m = re.fullmatch(r"### Question:\n(.*)\n\n### Format: Write a self-contained Python solution defining the function `[^`]+` .*", q, re.S)
        return dict(text=m.group(1), entry_point=task["entry_point"])
    if task["kind"] == "functional":
        m = re.fullmatch(r"### Question:\n(.*)\n\n### Format: " + re.escape(LCB_WITH_STARTER) + r"\n```python\n(.*)\n```\n\n" + re.escape(ANSWER), q, re.S)
        return dict(text=m.group(1), starter=m.group(2))
    m = re.fullmatch(r"### Question:\n(.*)\n\n### Format: " + re.escape(LCB_NO_STARTER) + r"\n```python\n# YOUR CODE HERE\n```\n\n" + re.escape(ANSWER), q, re.S)
    return dict(text=m.group(1))


def _p0(bench, kind, c, style=None):
    st = f"### Style: {style}\n\n" if style else ""
    if bench == "humanevalplus":
        return (f"### Question:\nComplete the following Python function so that it satisfies its docstring.\n\n{FENCE.format(c['stub'])}\n\n"
                f"### Format: Write the complete function (including the signature and any needed imports) "
                f"and enclose your code within delimiters.\n\n{st}{ANSWER}")
    if bench == "mbppplus":
        return (f"### Question:\n{c['text']}\n\n### Format: Write a self-contained Python solution defining the function "
                f"`{c['entry_point']}` and enclose your code within delimiters.\n\n{st}{ANSWER}")
    if kind == "functional":
        return f"### Question:\n{c['text']}\n\n### Format: {LCB_WITH_STARTER}\n{FENCE.format(c['starter'])}\n\n{st}{ANSWER}"
    return f"### Question:\n{c['text']}\n\n### Format: {LCB_NO_STARTER}\n```python\n# YOUR CODE HERE\n```\n\n{st}{ANSWER}"


def _p1(bench, kind, c):
    ans = "### Solution: (write it in the requested format, using backticks)\n\n"
    if bench == "humanevalplus":
        return (f"### Problem:\nImplement the Python function below so that it does what its docstring describes.\n\n{FENCE.format(c['stub'])}\n\n"
                f"### Output format: Give the full function (with its signature and any imports it needs) inside a code block.\n\n{ans}")
    if bench == "mbppplus":
        return (f"### Problem:\n{c['text']}\n\n### Output format: Give a self-contained Python solution that defines the function "
                f"`{c['entry_point']}`, inside a code block.\n\n{ans}")
    if kind == "functional":
        return (f"### Problem:\n{c['text']}\n\n### Output format: Build your solution on the starter code below and put your code inside a code block.\n"
                f"{FENCE.format(c['starter'])}\n\n{ans}")
    return (f"### Problem:\n{c['text']}\n\n### Output format: Your program must read the input from standard input, solve the problem and print "
            f"the answer to standard output (do not test directly on the sample inputs). Put your code inside a code block as shown below. "
            f"Make sure that, when the program runs, it reads the input, runs the algorithm and writes the output to STDOUT.\n"
            f"```python\n# YOUR CODE HERE\n```\n\n{ans}")


def _p2(bench, kind, c):
    if bench == "humanevalplus":
        return ("Please complete the Python function below so that it behaves exactly as its docstring describes. Reply with the complete "
                "function, including its signature and any imports it needs, in a ```python code block.\n\n" + FENCE.format(c["stub"]) + "\n")
    if bench == "mbppplus":
        return (f"Please solve the following problem in Python. Your answer should be a self-contained solution that defines a function "
                f"named `{c['entry_point']}`. Reply with the code in a ```python code block.\n\n{c['text']}\n")
    if kind == "functional":
        return ("Please solve the following problem in Python, starting from the starter code given after the problem. Reply with your "
                f"code in a ```python code block.\n\n{c['text']}\n\nStarter code:\n{FENCE.format(c['starter'])}\n")
    return ("Please solve the following problem in Python. Your program should read its input from standard input and write the answer "
            "to standard output; it should run the algorithm on whatever input it receives rather than testing directly on the sample "
            f"inputs. Reply with the complete program in a ```python code block.\n\n{c['text']}\n")


def _p3(bench, kind, c):
    fence = "- Put the code in a fenced code block (```python ... ```).\n"
    if bench == "humanevalplus":
        return (f"Task: complete the function below so that it satisfies its docstring.\n\n{FENCE.format(c['stub'])}\n\n"
                f"Requirements:\n- Return the complete function, including its signature and any required imports.\n{fence}")
    if bench == "mbppplus":
        return (f"Problem statement:\n{c['text']}\n\nRequirements:\n- Provide a self-contained Python solution.\n"
                f"- Define the function `{c['entry_point']}`.\n{fence}")
    if kind == "functional":
        return (f"Problem statement:\n{c['text']}\n\nStarter code:\n{FENCE.format(c['starter'])}\n\n"
                f"Requirements:\n- Write the solution using the starter code above.\n{fence}")
    return (f"Problem statement:\n{c['text']}\n\nRequirements:\n- Read the input from standard input (STDIN) and write the answer to "
            f"standard output (STDOUT).\n- Do not test directly on the sample inputs; the program must run the algorithm on the input it receives.\n{fence}")


def render(variant: str, bench: str, task: dict) -> tuple[str, str]:
    """-> (system message, user message)"""
    c, k = parse(bench, task), task["kind"]
    user = {"P0": lambda: _p0(bench, k, c), "P1": lambda: _p1(bench, k, c), "P2": lambda: _p2(bench, k, c),
            "P3": lambda: _p3(bench, k, c), "I1": lambda: _p0(bench, k, c, STYLE["I1"]),
            "I2": lambda: _p0(bench, k, c, STYLE["I2"])}[variant]()
    return SYSTEM[variant], user


def check(load_tasks) -> dict:
    """P0 re-rendered from parsed content must equal the frozen prompt for every task; content must appear in every variant."""
    out = {}
    for bench in ("humanevalplus", "mbppplus", "lcb"):
        tasks = load_tasks(bench); bad = 0
        for t in tasks:
            if render("P0", bench, t)[1] != t["prompt"]:
                bad += 1; continue
            c = parse(bench, t)
            for v in VARIANTS:
                u = render(v, bench, t)[1]
                if not all(val in u for key, val in c.items()):
                    bad += 1
        out[bench] = (len(tasks), bad)
    return out
