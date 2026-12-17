"""Trace recording: every thought, tool call and observation."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class TraceStep:
    """One turn of the agent loop."""

    index: int
    thought: str = ""
    tool: str = ""
    args: Dict[str, Any] = field(default_factory=dict)
    summary: str = ""
    ok: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "thought": self.thought,
            "tool": self.tool,
            "args": self.args,
            "summary": self.summary,
            "ok": self.ok,
        }


class Trace:
    """An ordered, exportable log of the run."""

    def __init__(self) -> None:
        self.steps: List[TraceStep] = []
        self.started_at = time.time()

    def record(self, step: TraceStep) -> TraceStep:
        self.steps.append(step)
        return step

    def to_list(self) -> List[Dict[str, Any]]:
        return [step.to_dict() for step in self.steps]

    def to_text(self) -> str:
        blocks: List[str] = []
        for step in self.steps:
            blocks.append("[{}] {}\n    {}".format(step.index, step.tool, step.summary))
        return "\n\n".join(blocks)

    def to_jsonl(self) -> str:
        return "\n".join(json.dumps(step.to_dict(), ensure_ascii=False) for step in self.steps)
