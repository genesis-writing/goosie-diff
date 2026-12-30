import json
import subprocess
import sys
import unittest
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TestCLI(unittest.TestCase):

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "goosie_diff.cli", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

    def test_text_output(self):
        result = self.run_cli(
            "examples/previous.json",
            "examples/current.json",
        )

        self.assertEqual(result.returncode, 0)
        self.assertIn("Added:    1", result.stdout)
        self.assertIn("Removed:  1", result.stdout)
        self.assertIn("Retained: 1", result.stdout)
        self.assertIn("list_articles", result.stdout)
        self.assertIn("get_article", result.stdout)
        self.assertIn("Downstream impact: unverified.", result.stdout)
        self.assertEqual(result.stderr, "")

    def test_json_output(self):
        result = self.run_cli(
            "examples/previous.json",
            "examples/current.json",
            "--format", "json",
        )

        self.assertEqual(result.returncode, 0)

        report = json.loads(result.stdout)

        self.assertEqual(report["scope"], "tool_interfaces")
        self.assertEqual(report["summary"], {
            "added": 1,
            "removed": 1,
            "retained": 1,
            "modified": 0,
        })

        self.assertEqual(report["findings"], [
            {
                "tool": "get_article",
                "change_type": "removed",
                "previous": "get_article",
                "current": None,
            },
            {
                "tool": "list_articles",
                "change_type": "added",
                "previous": None,
                "current": "list_articles",
            },
        ])

        self.assertEqual(
            report["retained_tools"], ["search_docs"]
        )
        self.assertEqual(
            report["downstream_impact"], "unverified"
        )
        self.assertEqual(
            report["runtime_behaviour"], "unverified"
        )
        self.assertEqual(result.stderr, "")

    def test_missing_file(self):
        result = self.run_cli(
            "missing.json",
            "examples/current.json",
        )

        self.assertEqual(result.returncode, 1)
        self.assertIn("Error:", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_invalid_arguments(self):
        result = self.run_cli()

        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertIn("usage:", result.stderr)

    def test_invalid_format(self):
        result = self.run_cli(
            "examples/previous.json",
            "examples/current.json",
            "--format", "xml",
        )

        self.assertEqual(result.returncode, 2)

    def test_identical_snapshots(self):
        result = self.run_cli(
            "examples/previous.json",
            "examples/previous.json",
            "--format", "json",
        )

        self.assertEqual(result.returncode, 0)

        report = json.loads(result.stdout)

        self.assertEqual(report["findings"], [])
        self.assertEqual(report["summary"], {
            "added": 0,
            "removed": 0,
            "retained": 2,
            "modified": 0,
        })

    def test_deterministic_output(self):
        args = (
            "examples/previous.json",
            "examples/current.json",
            "--format", "json",
        )

        first = self.run_cli(*args)
        second = self.run_cli(*args)

        self.assertEqual(first.returncode, 0)
        self.assertEqual(second.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)


    def test_modified_interfaces_json(self):
        result = self.run_cli(
            "examples/previous.json",
            "examples/modified.json",
            "--format", "json",
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")

        report = json.loads(result.stdout)

        self.assertEqual(report["summary"], {
            "added": 1,
            "removed": 1,
            "retained": 1,
            "modified": 1,
        })

        self.assertEqual(
            [finding["change_type"]
             for finding in report["findings"]],
            [
                "removed",
                "added",
                "description_changed",
                "input_schema_changed",
            ],
        )

        description = report["findings"][2]

        self.assertEqual(
            description["previous"],
            "Search documentation.",
        )
        self.assertEqual(
            description["current"],
            "Search published documentation only.",
        )

        schema = report["findings"][3]

        self.assertEqual(
            schema["previous"]["required"],
            ["query"],
        )
        self.assertEqual(
            schema["current"]["required"],
            ["query", "language"],
        )

    def test_modified_interfaces_text(self):
        result = self.run_cli(
            "examples/previous.json",
            "examples/modified.json",
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        self.assertIn("Modified: 1", result.stdout)
        self.assertIn("description_changed", result.stdout)
        self.assertIn("input_schema_changed", result.stdout)
        self.assertIn("Search documentation.", result.stdout)
        self.assertIn(
            "Search published documentation only.",
            result.stdout,
        )

    def test_invalid_snapshots(self):
        invalid_inputs = [
            "{invalid",
            "[]",
            '{"complete": false, "tools": []}',
            '{"complete": true, "tools": {}}',
            '{"complete": true, "tools": ['
            '{"name": "a", "inputSchema": {"type": "object"}},'
            '{"name": "a", "inputSchema": {"type": "object"}}]}',
        ]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.json"

            for content in invalid_inputs:
                with self.subTest(content=content):
                    path.write_text(content, encoding="utf-8")

                    result = self.run_cli(
                        "examples/previous.json",
                        str(path),
                        "--format", "json",
                    )

                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertIn("Error:", result.stderr)

    def test_modified_output_determinism(self):
        args = (
            "examples/previous.json",
            "examples/modified.json",
            "--format", "json",
        )

        first = self.run_cli(*args)
        second = self.run_cli(*args)

        self.assertEqual(first.returncode, 0)
        self.assertEqual(second.returncode, 0)
        self.assertEqual(first.stdout, second.stdout)
