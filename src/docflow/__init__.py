"""DocFlow - an AI agent that turns messy documents into runnable workflows."""

from .agent import Agent, AgentResult
from .config import Config
from .llm import LLM, OpenAICompatLLM, ScriptedLLM, SYSTEM_PROMPT
from .memory import ConversationMemory
from .samples import SAMPLE_DOC, SAMPLE_PATH
from .tools import Tool, ToolRegistry, default_tools, steps_from_requirements
from .trace import Trace, TraceStep

__version__ = "0.1.0"

__all__ = [
    "Agent",
    "AgentResult",
    "Config",
    "LLM",
    "OpenAICompatLLM",
    "ScriptedLLM",
    "SYSTEM_PROMPT",
    "ConversationMemory",
    "SAMPLE_DOC",
    "SAMPLE_PATH",
    "Tool",
    "ToolRegistry",
    "default_tools",
    "steps_from_requirements",
    "Trace",
    "TraceStep",
    "__version__",
]
