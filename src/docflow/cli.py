"""Command line entry point: python -m docflow demo | run <document>."""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import List, Optional

from .agent import Agent
from .config import Config
from .llm import OpenAICompatLLM, ScriptedLLM
from .samples import SAMPLE_DOC, SAMPLE_PATH


def build_llm(config: Config):
    """Pick a planner from the configuration."""
    kind = (config.llm or "scripted").lower()
    if kind in ("openai", "openai-compatible", "compat", "hosted"):
        if not config.base_url or not config.api_key:
            raise RuntimeError(
                "DOCFLOW_BASE_URL and DOCFLOW_API_KEY are required when DOCFLOW_LLM=openai"
            )
        return OpenAICompatLLM(
            base_url=config.base_url,
            api_key=config.api_key,
            model=config.model,
            temperature=config.temperature,
        )
    return ScriptedLLM()


def _print_result(result) -> None:
    print(result_trace(result))
    if result.workflow_path:
        print("")
        print("workflow -> {}".format(result.workflow_path))
        print("")
        print(result.workflow_text.rstrip())


def result_trace(result) -> str:
    blocks = []
    for step in result.trace:
        blocks.append("[{}] {}\n    {}".format(step["index"], step["tool"], step["summary"]))
    return "\n\n".join(blocks)


def _run(document: str, name: str, path: Optional[str], config: Config) -> int:
    agent = Agent(llm=build_llm(config), tools=None, config=config)
    result = agent.run(document, name=name, path=path)
    _print_result(result)
    return 0 if result.valid else 1


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="docflow",
        description="Turn messy documents into runnable workflows.",
    )
    parser.add_argument("--outdir", default=None, help="where workflow files are written (default: out)")
    subparsers = parser.add_subparsers(dest="command")

    demo = subparsers.add_parser("demo", help="Run the offline demo on the bundled sample document.")
    demo.add_argument("--name", default="release-checklist")
    demo.add_argument("--json", action="store_true", help="print the result as JSON")

    run = subparsers.add_parser("run", help="Run the agent on a document file.")
    run.add_argument("document", help="path to the source document")
    run.add_argument("--name", default="workflow")
    run.add_argument("--json", action="store_true", help="print the result as JSON")

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 2

    overrides = {"outdir": args.outdir} if getattr(args, "outdir", None) else {}
    config = Config.from_env(**overrides)

    if args.command == "demo":
        agent = Agent(llm=build_llm(config), tools=None, config=config)
        result = agent.run(SAMPLE_DOC, name=args.name, path=SAMPLE_PATH)
        if args.json:
            print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
        else:
            _print_result(result)
        return 0 if result.valid else 1

    if not os.path.isfile(args.document):
        print("no such document: {}".format(args.document), file=sys.stderr)
        return 2
    with open(args.document, "r", encoding="utf-8") as handle:
        document = handle.read()

    agent = Agent(llm=build_llm(config), tools=None, config=config)
    result = agent.run(document, name=args.name, path=args.document)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        _print_result(result)
    return 0 if result.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
