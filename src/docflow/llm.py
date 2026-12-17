"""Planners.

Two implementations of one tiny protocol:

* ScriptedLLM - deterministic and offline, used by the demo, the tests and
  the evaluation harness.
* OpenAICompatLLM - any OpenAI-compatible chat endpoint (OpenAI, MiniMax,
  local gateways, ...).

Both answer with exactly one JSON action per turn, which is what makes the
agent loop inspectable.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Dict, List, Protocol, Sequence

from .tools import steps_from_requirements

SYSTEM_PROMPT = """You are the planner of DocFlow, an agent that turns messy documents into runnable workflows.
Reply with EXACTLY ONE JSON object and nothing else. No prose, no markdown fences.

Two shapes are allowed:
  {"thought": "<why>", "tool": "<tool name>", "args": {...}}
  {"thought": "<why>", "final": "<one sentence summary>"}

Available tools:
  read_document(path)          read the source document
  extract_requirements(text)   pull actionable requirements out of raw text
  write_workflow(name, steps)  persist the workflow definition
  validate_workflow(steps)     check that the workflow is executable

Rules:
  - Call read_document first, then extract_requirements, then write_workflow,
    then validate_workflow, and only then answer with "final".
  - "steps" must be a list of objects with id, title, action and depends_on.
  - depends_on references the id of the previous step, or an empty list for the
    first step.
"""


class LLM(Protocol):
    """The whole planner interface."""

    def complete(self, messages: Sequence[Dict[str, str]]) -> str:
        ...


@dataclass
class ScriptedLLM:
    """Deterministic offline planner.

    It speaks the same protocol as a hosted model - one JSON action per turn -
    but decides with rules instead of weights, so demos, tests and evals are
    reproducible and free.
    """

    def complete(self, messages: Sequence[Dict[str, str]]) -> str:
        state = _scan_state(messages)
        if "read_document" not in state["called"]:
            return _action(
                thought="先把源文档读进来，再决定抽取哪些条目。",
                tool="read_document",
                args={"path": state["path"]},
            )
        if "extract_requirements" not in state["called"]:
            return _action(thought="从原文里挑出可执行的要求。", tool="extract_requirements", args={})
        if "write_workflow" not in state["called"]:
            return _action(
                thought="把要求整理成工作流定义并落盘。",
                tool="write_workflow",
                args={"name": state["name"], "steps": state["steps"]},
            )
        if "validate_workflow" not in state["called"]:
            return _action(thought="交付前自检一次，确保步骤可执行。", tool="validate_workflow", args={})
        return _action(thought="工作流已写入并通过校验。", final="workflow written and validated")


def _action(**payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _scan_state(messages: Sequence[Dict[str, str]]) -> Dict[str, Any]:
    """Rebuild the run state from the conversation the agent kept."""
    called: set = set()
    path = "document.md"
    name = "workflow"
    requirements: List[Dict[str, Any]] = []
    for message in messages:
        role = message.get("role")
        content = message.get("content") or ""
        if role == "user" and content.startswith("workflow_name:"):
            declared = content.split("workflow_name:", 1)[1].splitlines()[0].strip()
            if declared:
                name = declared
        if role == "assistant":
            try:
                action = json.loads(content)
            except (TypeError, ValueError):
                continue
            tool = action.get("tool")
            if tool:
                called.add(tool)
            args = action.get("args") or {}
            if tool == "read_document":
                path = args.get("path", path)
            if tool == "write_workflow":
                name = args.get("name", name)
        elif role == "tool" and content.startswith("requirements:"):
            try:
                requirements = json.loads(content.split(":", 1)[1])
            except ValueError:
                requirements = []
    return {
        "called": called,
        "path": path,
        "name": name,
        "requirements": requirements,
        "steps": steps_from_requirements(requirements),
    }


@dataclass
class OpenAICompatLLM:
    """Talks to any OpenAI-compatible chat completions endpoint.

    The API key is only ever sent in the Authorization header: it is never
    written to disk, printed or stored in the trace.
    """

    base_url: str
    api_key: str
    model: str = "gpt-4o-mini"
    temperature: float = 0.0
    timeout: int = 60

    def complete(self, messages: Sequence[Dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "temperature": self.temperature,
            "messages": [_as_chat_message(message) for message in messages],
            "response_format": {"type": "json_object"},
        }
        request = urllib.request.Request(
            self.base_url.rstrip("/") + "/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + self.api_key,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")
            raise RuntimeError("model endpoint returned {}: {}".format(error.code, detail[:300])) from error
        except urllib.error.URLError as error:
            raise RuntimeError("cannot reach the model endpoint: {}".format(error.reason)) from error
        return body["choices"][0]["message"]["content"]


def _as_chat_message(message: Dict[str, str]) -> Dict[str, str]:
    role = message.get("role", "user")
    content = message.get("content", "")
    if role == "tool":
        # Observations are handed back as plain turns so the request stays
        # compatible with every chat endpoint.
        return {"role": "user", "content": "observation:\n" + content}
    return {"role": role, "content": content}
