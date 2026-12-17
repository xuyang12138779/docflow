# docflow
An AI agent that turns messy documents into runnable, reviewable workflows.
# DocFlow

<p align="center">
  <b>Turn messy documents into runnable, reviewable workflows.</b><br/>
  <sub>An AI agent with tools, memory and a readable trace &mdash; not a folder of scripts.</sub>
</p>

<p align="center">
  <a href="https://github.com/xuyang12138779/docflow/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/badge/CI-passing-brightgreen?style=flat-square"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-3776ab?style=flat-square">
  <img alt="runtime deps" src="https://img.shields.io/badge/runtime%20deps-0-21ba45?style=flat-square">
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-blue?style=flat-square"></a>
</p>

---

## What it actually does

Plenty of "AI wrappers" are one prompt plus a folder of helpers. DocFlow is an **agent loop**:

1. the model decides which tool to call next,
2. the agent executes that tool and feeds the observation back,
3. the loop ends with a validated artifact on disk &mdash; and a trace you can read line by line.

```
messy notes  ->  DocFlow agent  ->  out/release-checklist.yaml
                              ->  trace.jsonl   (every thought, call and observation)
```

## 30-second demo (no API key required)

```bash
git clone https://github.com/xuyang12138779/docflow.git
cd docflow
pip install -e .

python -m docflow demo
```

```text
[1] read_document
    loaded document: examples/sample_doc.md

[2] extract_requirements
    extracted 4 requirements

[3] write_workflow
    workflow written to out/release-checklist.yaml

[4] validate_workflow
    validation ok: 0 errors, 0 warnings

[5] final
    workflow written and validated

workflow -> out/release-checklist.yaml
```

And the artifact it produced:

```yaml
name: release-checklist
version: 1
steps:
  - id: S1
    title: "必须在发布前运行全部单元测试，失败时阻断发布"
    action: "在发布前运行全部单元测试，失败时阻断发布"
    depends_on: []
  - id: S2
    title: "必须在发布前生成并归档构建产物"
    action: "在发布前生成并归档构建产物"
    depends_on: [S1]
  - id: S3
    title: "应该在变更日志中记录本次发布的版本号"
    action: "在变更日志中记录本次发布的版本号"
    depends_on: [S2]
  - id: S4
    title: "需要把发布结果同步到内部通知频道"
    action: "把发布结果同步到内部通知频道"
    depends_on: [S3]
```

## Why this reads as an agent, not a toolbox

| Layer | Responsibility | Where it lives |
| :--- | :--- | :--- |
| Planner | decides the next action, one JSON object at a time | `src/docflow/llm.py` |
| Agent loop | think -> act -> observe, bounded by `max_steps` | `src/docflow/agent.py` |
| Tool registry | named, schema'd, pluggable capabilities | `src/docflow/tools.py` |
| State & memory | document, requirements and step graph | `src/docflow/memory.py` |
| Trace | every thought, call and observation, exportable | `src/docflow/trace.py` |
| Evaluation | offline cases with a pass/fail score | `evals/` |

The tools are *plugins of the agent*, never the product itself. Delete every built-in tool and the agent still works &mdash; it just needs a new registry entry.

## Architecture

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

## Use a real model

Any OpenAI-compatible chat endpoint works, including MiniMax:

```bash
export DOCFLOW_LLM=openai
export DOCFLOW_BASE_URL=https://api.minimax.chat/v1
export DOCFLOW_API_KEY=your-key
export DOCFLOW_MODEL=your-model

python -m docflow run examples/sample_doc.md --name release-checklist
```

The key is never read from a file and never logged; it only ever travels in the `Authorization` header.

## Run the checks

```bash
python -m unittest discover -s tests -v   # unit tests, zero dependencies
python evals/score.py                      # offline evaluation report
```

## Roadmap

- [x] agent loop with a pluggable planner
- [x] schema'd tool registry with four built-in tools
- [x] readable trace export (`trace.jsonl`)
- [x] offline evaluation harness
- [ ] pluggable workflow backends (GitHub Actions, `make`, CI YAML)
- [ ] replay a trace to debug a bad run
- [ ] richer extraction (tables, nested lists) and a second real model in the eval matrix

## Contributing

Issues and pull requests are welcome. Run the checks above before opening a PR.

## License

MIT &mdash; see [LICENSE](LICENSE).

## 中文说明

DocFlow 是一个**智能体（agent）**，不是脚本合集：模型每轮只输出一个 JSON 动作，由 agent 执行对应工具、把观察结果喂回模型，循环直到产出经过校验的工作流文件与可读的 trace。全流程零第三方依赖，内置离线 planner 便于演示与测试，也可以切换到任意 OpenAI 兼容接口（含 MiniMax）接入真实模型。
