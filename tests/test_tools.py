import unittest

from docflow.tools import (
    ToolRegistry,
    extract_requirements,
    steps_from_requirements,
    to_yaml,
    validate_workflow,
)


class ExtractRequirementsTest(unittest.TestCase):
    def test_only_actionable_lines_are_extracted(self):
        text = "- [ ] 必须完成发布\n- 不负责灰度策略\n随便一段说明\n"
        items = extract_requirements(text)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["action"], "完成发布")
        self.assertEqual(items[0]["id"], "R1")

    def test_english_keywords_work_too(self):
        items = extract_requirements("- must archive the build artifacts\n")
        self.assertEqual(items[0]["action"], "archive the build artifacts")


class WorkflowTest(unittest.TestCase):
    def test_steps_form_a_linear_chain(self):
        steps = steps_from_requirements(
            [{"title": "first", "action": "a"}, {"title": "second", "action": "b"}]
        )
        self.assertEqual(steps[0]["depends_on"], [])
        self.assertEqual(steps[1]["depends_on"], ["S1"])

    def test_validation_reports_broken_workflows(self):
        report = validate_workflow(
            [{"id": "S1", "title": "", "action": "x", "depends_on": ["S9"]}]
        )
        self.assertFalse(report["ok"])
        self.assertEqual(len(report["errors"]), 2)

    def test_yaml_has_the_expected_shape(self):
        text = to_yaml("demo", steps_from_requirements([{"title": "t", "action": "a"}]))
        self.assertIn("name: demo", text)
        self.assertIn("  - id: S1", text)
        self.assertIn("    depends_on: []", text)


class RegistryTest(unittest.TestCase):
    def test_unknown_tool_raises(self):
        registry = ToolRegistry()
        with self.assertRaises(KeyError):
            registry.get("nope")

    def test_builtin_registry_exposes_four_tools(self):
        from docflow.tools import default_tools

        registry = default_tools()
        self.assertEqual(
            registry.names(),
            ["extract_requirements", "read_document", "validate_workflow", "write_workflow"],
        )
