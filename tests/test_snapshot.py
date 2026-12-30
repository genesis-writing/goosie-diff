import json
import tempfile
import unittest
from pathlib import Path

from goosie_diff.snapshot import load_snapshot, validate_snapshot


class TestSnapshot(unittest.TestCase):

    def setUp(self):
        self.tool = {
            "name": "search_docs",
            "description": "Search documentation.",
            "inputSchema": {"type": "object"},
        }

        self.snapshot = {
            "complete": True,
            "tools": [self.tool],
        }

    def test_valid_snapshot(self):
        self.assertEqual(
            validate_snapshot(self.snapshot),
            [self.tool],
        )

    def test_empty_snapshot(self):
        self.assertEqual(
            validate_snapshot({"complete": True, "tools": []}),
            [],
        )

    def test_invalid_snapshot_type(self):
        with self.assertRaises(ValueError):
            validate_snapshot([])

    def test_incomplete_snapshot(self):
        self.snapshot["complete"] = False

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_missing_completeness(self):
        del self.snapshot["complete"]

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_non_boolean_completeness(self):
        self.snapshot["complete"] = 1

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_paginated_snapshot(self):
        self.snapshot["nextCursor"] = "another-page"

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_duplicate_tool_names(self):
        self.snapshot["tools"].append(self.tool.copy())

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_missing_tools(self):
        del self.snapshot["tools"]

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_missing_schema(self):
        del self.tool["inputSchema"]

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_invalid_schema_type(self):
        self.tool["inputSchema"] = {"type": "string"}

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_invalid_description(self):
        self.tool["description"] = 123

        with self.assertRaises(ValueError):
            validate_snapshot(self.snapshot)

    def test_optional_description(self):
        del self.tool["description"]

        self.assertEqual(
            validate_snapshot(self.snapshot),
            [self.tool],
        )

    def test_load_valid_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text(
                json.dumps(self.snapshot),
                encoding="utf-8",
            )

            self.assertEqual(load_snapshot(path), [self.tool])

    def test_malformed_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text("{invalid", encoding="utf-8")

            with self.assertRaises(json.JSONDecodeError):
                load_snapshot(path)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text(
                '{"complete": true, "complete": false, "tools": []}',
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):
                load_snapshot(path)

    def test_invalid_json_constant(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text(
                '{"complete": true, "tools": [], "extra": NaN}',
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):
                load_snapshot(path)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"

            with self.assertRaises(FileNotFoundError):
                load_snapshot(path)

 
    def test_numeric_overflow(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text(
                '{"complete": true, "tools": [], "extra": 1e999}',
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):
                load_snapshot(path)

    def test_invalid_tool_names(self):
        for name in ("", " ", " search_docs", "search_docs ", 123, None):
            with self.subTest(name=name):
                self.tool["name"] = name

                with self.assertRaises(ValueError):
                    validate_snapshot(self.snapshot)

    def test_invalid_tool_inventory(self):
        for tools in (None, {}, "tools", [123]):
            with self.subTest(tools=tools):
                self.snapshot["tools"] = tools

                with self.assertRaises(ValueError):
                    validate_snapshot(self.snapshot)

    def test_duplicate_nested_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "snapshot.json"
            path.write_text(
                '{"complete": true, "tools": ['
                '{"name": "a", "name": "b", '
                '"inputSchema": {"type": "object"}}]}',
                encoding="utf-8",
            )

            with self.assertRaises(ValueError):
                load_snapshot(path)