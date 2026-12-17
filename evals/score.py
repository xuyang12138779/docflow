"""Offline evaluation harness.

Runs the agent over every case in cases.jsonl and reports how many pass.
No API key required.

    python evals/score.py
"""

from __future__ import annotations

import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from docflow import Agent, Config, ScriptedLLM  # noqa: E402


def load_cases(path: str):
    cases = []
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                cases.append(json.loads(line))
    return cases


def run_case(case, outdir: str) -> bool:
    config = Config(outdir=outdir)
    agent = Agent(llm=ScriptedLLM(), tools=None, config=config)
    result = agent.run(case["doc"], name=case["id"], path=case["id"] + ".md")
    expected = case.get("expect_steps", 0)
    passed = len(result.steps) == expected and result.valid
    status = "PASS" if passed else "FAIL"
    print(
        "{:<4} {:<18} steps={} expected={} valid={}".format(
            status, case["id"], len(result.steps), expected, result.valid
        )
    )
    return passed


def main() -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    cases = load_cases(os.path.join(here, "cases.jsonl"))
    passed = 0
    with tempfile.TemporaryDirectory() as outdir:
        for case in cases:
            if run_case(case, outdir):
                passed += 1
    print("")
    print("{}/{} cases passed".format(passed, len(cases)))
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
