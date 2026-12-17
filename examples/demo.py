"""Run the agent outside the CLI and print the whole trace.

    pip install -e .
    python examples/demo.py
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from docflow import Agent, Config, ScriptedLLM  # noqa: E402
from docflow.samples import SAMPLE_DOC, SAMPLE_PATH  # noqa: E402


def main() -> int:
    config = Config.from_env(outdir=os.path.join("out"))
    agent = Agent(llm=ScriptedLLM(), tools=None, config=config)
    result = agent.run(SAMPLE_DOC, name="release-checklist", path=SAMPLE_PATH)

    for step in result.trace:
        print("[{}] {}".format(step["index"], step["tool"]))
        print("    {}".format(step["summary"]))
        print("")

    print("workflow -> {}".format(result.workflow_path))
    print("")
    print(result.workflow_text.rstrip())
    print("")
    print(json.dumps({"steps": len(result.steps), "valid": result.valid}, ensure_ascii=False))
    return 0 if result.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
