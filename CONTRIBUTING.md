# Contributing to DocFlow

Thanks for taking the time to contribute.

## Getting set up

```bash
git clone https://github.com/xuyang12138779/docflow.git
cd docflow
pip install -e ".[dev]"
```

## Before you open a pull request

```bash
python -m unittest discover -s tests -v
python evals/score.py
```

Both commands run offline and need no API key.

## Adding a tool

1. Write a small function that takes keyword arguments and returns a JSON-friendly value.
2. Register it in `src/docflow/tools.py` with a name, a description and a parameter schema.
3. Add a unit test in `tests/test_tools.py`.
4. Mention it in the README tool table.

## Design rules

- Keep the runtime dependency-free. Standard library only.
- The planner never touches the filesystem directly; it only requests tool calls.
- Every tool call must end up in the trace.
- New behaviour needs an eval case in `evals/cases.jsonl`.
