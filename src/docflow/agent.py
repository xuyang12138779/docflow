"""The agent loop: think -> act -> observe, until an artifact exists."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .config import Config
from .llm import LLM, SYSTEM_PROMPT
from .memory import ConversationMemory
from .tools import ToolRegistry, default_tools, steps_from_requirements
from .trace import Trace, TraceStep


@dataclass
class AgentResult:
    """What one run produced."""

    name: str
    workflow_path: str = ""
    workflow_text: str = ""
    steps: List[Dict[str, Any]] = field(default_factory=list)
    valid: bool = False
    trace: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "workflow_path": self.workflow_path,
            "workflow_text": self.workflow_text,
            "steps": self.steps,
            "valid": self.valid,
            "trace": self.trace,
        }


class Agent:
    """Runs the planner against a registry of tools.

    The planner proposes one action per turn. The agent executes it, records
    what happened and hands the observation back. A failing tool is data, not
    a crash: the run keeps going and the trace shows the error.
    """

    def __init__(
        self,
        llm: LLM,
        tools: Optional[ToolRegistry] = None,
        config: Optional[Config] = None,
    ) -> None:
        self.llm = llm
        self.config = config or Config()
        self.tools = tools

    def run(self, document: str, name: str = "workflow", path: Optional[str] = None) -> AgentResult:
        """Turn a document into a workflow definition."""
        documents = {path: document} if path else {}
        registry = self.tools
        if registry is None:
            registry = default_tools(documents=documents, outdir=self.config.outdir)

        state: Dict[str, Any] = {
            "name": name,
            "document": document,
            "requirements": [],
            "steps": [],
            "workflow_path": "",
            "valid": False,
        }
        memory = ConversationMemory(SYSTEM_PROMPT)
        memory.add(
            "user",
            "workflow_name: {}\nsource_path: {}\n\n<<<DOCUMENT>>>\n{}\n<<<END>>>".format(
                name, path or "inline", document
            ),
        )
        trace = Trace()

        for index in range(1, self.config.max_steps + 1):
            raw = self.llm.complete(memory.messages())
            action = _parse_action(raw)
            if action is None:
                trace.record(
                    TraceStep(
                        index=index,
                        thought="the planner returned something unusable",
                        tool="-",
                        summary="could not parse the planner response",
                        ok=False,
                    )
                )
                break

            thought = str(action.get("thought", ""))
            if "final" in action:
                trace.record(
                    TraceStep(
                        index=index,
                        thought=thought,
                        tool="final",
                        summary=str(action.get("final", "")),
                        ok=True,
                    )
                )
                break

            tool_name = str(action.get("tool", ""))
            args = _complete_args(tool_name, dict(action.get("args") or {}), state)
            try:
                observation, summary = self._observe(registry, tool_name, args, state)
                ok = True
            except Exception as error:
                observation = "error: {}".format(error)
                summary = "tool failed: {}".format(error)
                ok = False

            trace.record(
                TraceStep(
                    index=index,
                    thought=thought,
                    tool=tool_name,
                    args=_summarize_args(args),
                    summary=summary,
                    ok=ok,
                )
            )
            memory.add("assistant", json.dumps(action, ensure_ascii=False))
            memory.add("tool", observation)

        return self._result(name, state, trace)

    def _observe(
        self,
        registry: ToolRegistry,
        tool_name: str,
        args: Dict[str, Any],
        state: Dict[str, Any],
    ):
        """Run one tool and turn its result into an observation plus a summary."""
        if tool_name == "read_document":
            payload = registry.call(tool_name, args)
            state["document"] = payload.get("text", "")
            return "document: " + state["document"], "loaded document: " + payload.get("path", "")

        if tool_name == "extract_requirements":
            payload = registry.call(tool_name, args)
            state["requirements"] = payload
            state["steps"] = steps_from_requirements(payload)
            return (
                "requirements: " + json.dumps(payload, ensure_ascii=False),
                "extracted {} requirements".format(len(payload)),
            )

        if tool_name == "write_workflow":
            payload = registry.call(tool_name, args)
            state["workflow_path"] = payload.get("path", "")
            return (
                "workflow written to " + state["workflow_path"],
                "workflow written to " + state["workflow_path"],
            )

        if tool_name == "validate_workflow":
            payload = registry.call(tool_name, args)
            errors = payload.get("errors", [])
            warnings = payload.get("warnings", [])
            state["valid"] = bool(payload.get("ok"))
            if payload.get("ok"):
                summary = "validation ok: {} errors, {} warnings".format(len(errors), len(warnings))
            else:
                summary = "validation failed: {} errors".format(len(errors))
            return "validation: " + json.dumps(payload, ensure_ascii=False), summary

        payload = registry.call(tool_name, args)
        return json.dumps(payload, ensure_ascii=False, default=str), "tool returned a result"

    def _result(self, name: str, state: Dict[str, Any], trace: Trace) -> AgentResult:
        workflow_path = state.get("workflow_path", "")
        workflow_text = ""
        if workflow_path and os.path.isfile(workflow_path):
            with open(workflow_path, "r", encoding="utf-8") as handle:
                workflow_text = handle.read()
        return AgentResult(
            name=name,
            workflow_path=workflow_path,
            workflow_text=workflow_text,
            steps=state.get("steps", []),
            valid=bool(state.get("valid")),
            trace=trace.to_list(),
        )


def _complete_args(tool_name: str, args: Dict[str, Any], state: Dict[str, Any]) -> Dict[str, Any]:
    """Fill in the context a planner may have left implicit."""
    if tool_name == "extract_requirements" and not args.get("text"):
        args["text"] = state["document"]
    if tool_name in ("write_workflow", "validate_workflow") and not args.get("steps"):
        args["steps"] = state["steps"]
    if tool_name == "write_workflow" and not args.get("name"):
        args["name"] = state.get("name", "workflow")
    return args


def _parse_action(raw: Any) -> Optional[Dict[str, Any]]:
    """Read one JSON action out of the planner response."""
    if raw is None:
        return None
    text = str(raw).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text[:4].lower() == "json":
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        action = json.loads(text[start:end + 1])
    except ValueError:
        return None
    return action if isinstance(action, dict) else None


def _summarize_args(args: Dict[str, Any]) -> Dict[str, Any]:
    """Keep the trace readable by shortening long argument values."""
    summary: Dict[str, Any] = {}
    for key, value in args.items():
        if isinstance(value, list):
            summary[key] = "[{} items]".format(len(value))
        elif isinstance(value, str) and len(value) > 80:
            summary[key] = value[:77] + "..."
        else:
            summary[key] = value
    return summary
