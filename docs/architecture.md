# Architecture

## The loop

```mermaid
flowchart LR
    D[User document] --> A[Agent loop]
    A --> L[LLM planner]
    L -->|one action per turn| A
    A --> R[Tool registry]
    R --> T1[read_document]
    R --> T2[extract_requirements]
    R --> T3[write_workflow]
    R --> T4[validate_workflow]
    T1 --> S[(State)]
    T2 --> S
    T3 --> S
    T4 --> S
    S --> A
    A --> O[Workflow artifact]
    A --> TR[Trace log]
```

Each turn is one JSON object:

```json
{"thought": "why this action", "tool": "extract_requirements", "args": {}}
```

The agent parses it, executes the tool, turns the result into an observation,
appends the observation to the conversation and asks the planner again. The
run ends when the planner answers with `final` or when `max_steps` is hit.

## Layers

| Module | Responsibility |
| :--- | :--- |
| `agent.py` | the loop, argument completion, observation formatting |
| `llm.py` | the planner protocol plus the scripted and hosted implementations |
| `tools.py` | tool registry and the four built-in tools |
| `memory.py` | the message list handed to the planner, with trimming |
| `trace.py` | the ordered log of the run, exportable as JSONL |
| `config.py` | environment driven settings |

## Design rules

1. **The planner never touches the disk.** It can only request a tool call.
2. **Context is completed by the agent.** A planner may omit `text` or
   `steps`; the agent fills them from the current state, so a weak planner
   still produces a coherent run.
3. **A failing tool is data.** The observation carries the error and the loop
   continues, so the trace shows what went wrong.
4. **Every call is recorded.** Thoughts, arguments, summaries and the exit
   status of each step land in the trace.

## Adding a tool

```python
from docflow import ToolRegistry

registry = ToolRegistry()

@registry.tool(
    "notify_slack",
    "Post a short message to a channel.",
    {"type": "object", "properties": {"channel": {"type": "string"}, "text": {"type": "string"}}},
)
def notify_slack(channel: str, text: str) -> dict:
    ...
    return {"ok": True}
```

The planner sees the name, the description and the schema, and can start
calling it on the next turn.

## Swapping the planner

```python
from docflow import Agent, Config, OpenAICompatLLM

config = Config.from_env()
agent = Agent(llm=OpenAICompatLLM(config.base_url, config.api_key, config.model), config=config)
```
