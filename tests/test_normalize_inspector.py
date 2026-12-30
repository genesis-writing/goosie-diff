import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from goosie_diff.normalize_inspector import load_capture, normalize_capture
from goosie_diff.snapshot import load_snapshot


TOOL = {
    "name": "search_docs",
    "description": "Search documentation.",
    "inputSchema": {"type": "object"},
    "annotations": {"readOnlyHint": True},
    "title": "Search docs",
}

CAPTURE = {"result": {"tools": [TOOL]}}


class TestNormalizeInspector(unittest.TestCase):
    def test_preserves_tool_metadata(self):
        snapshot = normalize_capture(
            CAPTURE, confirmed_complete=True
        )
        self.assertEqual(
            snapshot, {"complete": True, "tools": [TOOL]}
        )

    def test_requires_confirmation(self):
        with self.assertRaises(ValueError):
            normalize_capture(
                CAPTURE, confirmed_complete=False
            )

    def test_rejects_unsupported_captures(self):
        invalid = [
            [],
            {"tools": []},
            {"error": {"message": "Collection failed"}},
            {"result": None},
            {"result": {}},
            {"result": {"tools": [], "nextCursor": "page2"}},
            {"result": {"tools": [], "nextCursor": None}},
            {"result": {"tools": []}, "nextCursor": "page2"},
            {"result": {"tools": []}, "error": None},
        ]

        for capture in invalid:
            with self.subTest(capture=capture):
                with self.assertRaises(ValueError):
                    normalize_capture(
                        capture, confirmed_complete=True
                    )

    def test_reuses_tool_validation(self):
        invalid_tools = [
            None,
            [TOOL, TOOL],
            [{"name": ""}],
            [{"name": "test", "inputSchema": {}}],
            [{**TOOL, "description": 123}],
        ]

        for tools in invalid_tools:
            with self.subTest(tools=tools):
                with self.assertRaises(ValueError):
                    normalize_capture(
                        {"result": {"tools": tools}},
                        confirmed_complete=True,
                    )

    def test_reuses_json_parsing_safeguards(self):
        invalid_json = [
            '{"result":',
            '{"result":{"tools":[],"tools":[]}}',
            '{"result":{"tools":NaN}}',
            '{"result":{"tools":1e999}}',
        ]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "capture.json"

            for content in invalid_json:
                with self.subTest(content=content):
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        load_capture(path)

    def run_helper(self, source, output, confirm=True):
        command = [
            sys.executable,
            "-m",
            "goosie_diff.normalize_inspector",
            str(source),
            str(output),
        ]

        if confirm:
            command.append("--confirm-complete")

        return subprocess.run(
            command, capture_output=True, text=True
        )

    def test_cli_deterministic_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "capture.json"
            first = root / "first.json"
            second = root / "second.json"

            original = json.dumps(CAPTURE)
            source.write_text(original, encoding="utf-8")

            for output in (first, second):
                result = self.run_helper(source, output)
                self.assertEqual(
                    result.returncode, 0, result.stderr
                )
                self.assertEqual(load_snapshot(output), [TOOL])

            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(
                source.read_text(encoding="utf-8"), original
            )

    def test_cli_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "capture.json"
            output = root / "snapshot.json"
            source.write_text(
                json.dumps(CAPTURE), encoding="utf-8"
            )

            result = self.run_helper(
                source, output, confirm=False
            )

            self.assertEqual(result.returncode, 2)
            self.assertFalse(output.exists())

    def test_cli_invalid_capture_creates_no_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "capture.json"
            output = root / "snapshot.json"
            source.write_text("invalid JSON", encoding="utf-8")

            result = self.run_helper(source, output)

            self.assertEqual(result.returncode, 1)
            self.assertFalse(output.exists())
            self.assertTrue(result.stderr)

    def test_cli_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "capture.json"
            output = root / "snapshot.json"

            original = json.dumps(CAPTURE)
            source.write_text(original, encoding="utf-8")
            output.write_text("existing content", encoding="utf-8")

            for target in (source, output):
                result = self.run_helper(source, target)
                self.assertEqual(result.returncode, 1)

            self.assertEqual(
                source.read_text(encoding="utf-8"), original
            )
            self.assertEqual(
                output.read_text(encoding="utf-8"),
                "existing content",
            )


if __name__ == "__main__":
    unittest.main()
