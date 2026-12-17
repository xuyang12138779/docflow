# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-17

### Added
- Agent loop with a bounded think/act/observe cycle.
- Pluggable planner interface with two providers: `ScriptedLLM` (offline, deterministic)
  and `OpenAICompatLLM` (any OpenAI-compatible chat endpoint).
- Schema'd tool registry with four built-in tools: `read_document`,
  `extract_requirements`, `write_workflow`, `validate_workflow`.
- Conversation memory with trimming, and a trace recorder that exports JSONL.
- CLI: `python -m docflow demo` and `python -m docflow run <document>`.
- Offline evaluation harness in `evals/` and unit tests in `tests/`.
