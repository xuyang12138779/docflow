"""Runtime configuration.

Every knob is environment driven, so the same code runs unchanged on a laptop,
in a container and in CI.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any


@dataclass
class Config:
    """Settings for one agent run."""

    llm: str = "scripted"
    base_url: str = ""
    api_key: str = ""
    model: str = "gpt-4o-mini"
    max_steps: int = 8
    temperature: float = 0.0
    outdir: str = "out"

    @classmethod
    def from_env(cls, **overrides: Any) -> "Config":
        config = cls(
            llm=os.getenv("DOCFLOW_LLM", "scripted"),
            base_url=os.getenv("DOCFLOW_BASE_URL", ""),
            api_key=os.getenv("DOCFLOW_API_KEY", ""),
            model=os.getenv("DOCFLOW_MODEL", "gpt-4o-mini"),
            max_steps=int(os.getenv("DOCFLOW_MAX_STEPS", "8")),
            temperature=float(os.getenv("DOCFLOW_TEMPERATURE", "0")),
            outdir=os.getenv("DOCFLOW_OUTDIR", "out"),
        )
        for key, value in overrides.items():
            if value is not None:
                setattr(config, key, value)
        return config
