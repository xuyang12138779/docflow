import os
import tempfile
import unittest

from docflow import Agent, Config, ScriptedLLM
from docflow.samples import SAMPLE_DOC, SAMPLE_PATH


class AgentLoopTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.config = Config(outdir=self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_run_produces_a_valid_workflow(self):
        agent = Agent(llm=ScriptedLLM(), tools=None, config=self.config)
        result = agent.run(SAMPLE_DOC, name="release-checklist", path=SAMPLE_PATH)
        self.assertTrue(result.valid)
        self.assertEqual(len(result.steps), 4)
        self.assertTrue(os.path.isfile(result.workflow_path))
        self.assertIn("name: release-checklist", result.workflow_text)

    def test_trace_records_every_tool_call(self):
        agent = Agent(llm=ScriptedLLM(), tools=None, config=self.config)
        result = agent.run(SAMPLE_DOC, name="release-checklist", path=SAMPLE_PATH)
        tools = [step["tool"] for step in result.trace]
        self.assertEqual(
            tools,
            [
                "read_document",
                "extract_requirements",
                "write_workflow",
                "validate_workflow",
                "final",
            ],
        )

    def test_workflow_steps_are_linear(self):
        agent = Agent(llm=ScriptedLLM(), tools=None, config=self.config)
        result = agent.run(SAMPLE_DOC, name="release-checklist", path=SAMPLE_PATH)
        self.assertEqual(result.steps[0]["depends_on"], [])
        self.assertEqual(result.steps[1]["depends_on"], ["S1"])

    def test_long_arguments_are_summarised_in_the_trace(self):
        agent = Agent(llm=ScriptedLLM(), tools=None, config=self.config)
        result = agent.run(SAMPLE_DOC, name="release-checklist", path=SAMPLE_PATH)
        write_step = [step for step in result.trace if step["tool"] == "write_workflow"][0]
        self.assertEqual(write_step["args"]["steps"], "[4 items]")
