"""The tools the agent can call.

A tool is a small, named, schema'd function. The planner never touches the
filesystem by itself: it asks for a tool call, the agent executes it and
feeds the observation back into the conversation.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

KEYWORDS = ("必须", "应该", "需要", "应", "must", "should", "shall")
REQUIREMENT_PATTERN = re.compile(r"^[-*]\s*(?:\[[ xX]\]\s*)?(.+)$")


@dataclass
class Tool:
    """A capability the agent may invoke."""

    name: str
    description: str
    parameters: Dict[str, Any]
    func: Callable[..., Any]

    def spec(self) -> Dict[str, Any]:
        return {"name": self.name, "description": self.description, "parameters": self.parameters}


class ToolRegistry:
    """Holds the tools the planner is allowed to call."""

    def __init__(self) -> None:
        self._tools: Dict[str, Tool] = {}

    def register(self, tool: Tool) -> Tool:
        self._tools[tool.name] = tool
        return tool

    def tool(
        self,
        name: str,
        description: str,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Register a function as a tool."""

        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            self.register(Tool(name=name, description=description, parameters=parameters or {}, func=func))
            return func

        return decorator

    def get(self, name: str) -> Tool:
        if name not in self._tools:
            raise KeyError("unknown tool: {}".format(name))
        return self._tools[name]

    def names(self) -> List[str]:
        return sorted(self._tools)

    def specs(self) -> List[Dict[str, Any]]:
        return [self._tools[name].spec() for name in self.names()]

    def call(self, name: str, args: Dict[str, Any]) -> Any:
        return self.get(name).func(**args)


def read_document(path: str, documents: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Return the text of a document, either inline or from disk."""
    if documents and path in documents:
        text = documents[path]
    elif os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    else:
        raise FileNotFoundError("no such document: {}".format(path))
    return {"path": path, "chars": len(text), "text": text}


def extract_requirements(text: str) -> List[Dict[str, Any]]:
    """Pull actionable requirements out of raw document text."""
    items: List[Dict[str, Any]] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        match = REQUIREMENT_PATTERN.match(line)
        if not match:
            continue
        sentence = match.group(1).strip()
        lowered = sentence.lower()
        keyword = next((word for word in KEYWORDS if lowered.startswith(word)), None)
        if keyword is None:
            continue
        items.append(
            {
                "id": "R{}".format(len(items) + 1),
                "title": sentence,
                "action": sentence[len(keyword):].strip(" :："),
                "source_line": number,
            }
        )
    return items


def steps_from_requirements(requirements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Turn requirements into a linear workflow step graph."""
    steps: List[Dict[str, Any]] = []
    previous: Optional[str] = None
    for requirement in requirements:
        step = {
            "id": "S{}".format(len(steps) + 1),
            "title": requirement.get("title", ""),
            "action": requirement.get("action", ""),
            "depends_on": [previous] if previous else [],
        }
        steps.append(step)
        previous = step["id"]
    return steps


def to_yaml(name: str, steps: List[Dict[str, Any]]) -> str:
    """Render a workflow as YAML without pulling in a YAML dependency."""
    lines = ["name: {}".format(name), "version: 1", "steps:"]
    for step in steps:
        lines.append("  - id: {}".format(step.get("id", "")))
        lines.append("    title: {}".format(_quote(step.get("title", ""))))
        lines.append("    action: {}".format(_quote(step.get("action", ""))))
        dependencies = ", ".join(str(item) for item in (step.get("depends_on") or []))
        lines.append("    depends_on: [{}]".format(dependencies))
    return "\n".join(lines) + "\n"


def _quote(value: Any) -> str:
    text = str(value).replace('"', '\\"')
    return '"{}"'.format(text)


def write_workflow(name: str, steps: List[Dict[str, Any]], outdir: str = "out") -> Dict[str, Any]:
    """Persist the workflow definition to disk."""
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "{}.yaml".format(name))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(to_yaml(name, steps))
    return {"path": path, "steps": len(steps)}


def validate_workflow(steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Check that a workflow is executable before handing it over."""
    errors: List[str] = []
    warnings: List[str] = []
    seen = set()
    for index, step in enumerate(steps, start=1):
        for field_name in ("id", "title", "action"):
            if not str(step.get(field_name, "")).strip():
                errors.append("step {} is missing '{}'".format(index, field_name))
        step_id = str(step.get("id", ""))
        if step_id in seen:
            errors.append("duplicate step id: {}".format(step_id))
        seen.add(step_id)
    known = {str(step.get("id", "")) for step in steps}
    for index, step in enumerate(steps, start=1):
        for dependency in step.get("depends_on") or []:
            if str(dependency) not in known:
                errors.append("step {} depends on unknown step {}".format(index, dependency))
    if not steps:
        warnings.append("workflow has no steps")
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def default_tools(documents: Optional[Dict[str, str]] = None, outdir: str = "out") -> ToolRegistry:
    """Build the registry with the four built-in tools."""
    registry = ToolRegistry()

    @registry.tool(
        "read_document",
        "Read a source document and return its full text.",
        {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]},
    )
    def _read(path: str) -> Dict[str, Any]:
        return read_document(path, documents)

    @registry.tool(
        "extract_requirements",
        "Extract actionable requirements from raw text.",
        {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]},
    )
    def _extract(text: str) -> List[Dict[str, Any]]:
        return extract_requirements(text)

    @registry.tool(
        "write_workflow",
        "Write the workflow definition to disk.",
        {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "steps": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["name", "steps"],
        },
    )
    def _write(name: str, steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        return write_workflow(name, steps, outdir)

    @registry.tool(
        "validate_workflow",
        "Validate that a workflow is executable.",
        {"type": "object", "properties": {"steps": {"type": "array", "items": {"type": "object"}}}},
    )
    def _validate(steps: List[Dict[str, Any]]) -> Dict[str, Any]:
        return validate_workflow(steps)

    return registry
