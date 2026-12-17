# Getting started

## Install

```bash
git clone https://github.com/xuyang12138779/docflow.git
cd docflow
pip install -e ".[dev]"
```

## Run the offline demo

No API key, no network:

```bash
python -m docflow demo
```

It reads the bundled sample document, extracts four requirements, writes
`out/release-checklist.yaml` and prints the whole trace.

## Run it on your own document

```bash
python -m docflow run path/to/notes.md --name my-workflow
```

## Use a hosted model

Any OpenAI-compatible endpoint works:

```bash
export DOCFLOW_LLM=openai
export DOCFLOW_BASE_URL=https://api.minimax.chat/v1
export DOCFLOW_API_KEY=your-key
export DOCFLOW_MODEL=your-model

python -m docflow run path/to/notes.md --name my-workflow
```

| Variable | Meaning |
| :--- | :--- |
| `DOCFLOW_LLM` | `scripted` (default, offline) or `openai` |
| `DOCFLOW_BASE_URL` | base URL of the chat completions endpoint |
| `DOCFLOW_API_KEY` | sent only in the Authorization header |
| `DOCFLOW_MODEL` | model identifier |
| `DOCFLOW_MAX_STEPS` | how many turns one run may take (default 8) |
| `DOCFLOW_TEMPERATURE` | sampling temperature (default 0) |
| `DOCFLOW_OUTDIR` | where workflows are written (default `out`) |

## Machine readable output

```bash
python -m docflow demo --json
```

Prints the workflow, the step list and the full trace as JSON.

## Checks

```bash
python -m unittest discover -s tests -v
python evals/score.py
```
