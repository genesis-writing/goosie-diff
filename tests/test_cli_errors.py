import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

class TestCommandLineErrors(unittest.TestCase):
    def run_command(self, module, *args):
        return subprocess.run(
            [sys.executable, "-m", module, *map(str, args)],
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_cli_rejects_excessive_nesting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            deep = root / "deep.json"
            valid = root / "valid.json"
            deep.write_text("[" * 10000 + "0" + "]" * 10000)
            valid.write_text('{"complete": true, "tools": []}')

            result = self.run_command("goosie_diff.cli", deep, valid)

            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("nesting", result.stderr.lower())
            self.assertNotIn("Traceback", result.stderr)

    def test_normalizer_rejects_excessive_nesting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "capture.json"
            output = root / "snapshot.json"
            source.write_text("[" * 10000 + "0" + "]" * 10000)

            result = self.run_command(
                "goosie_diff.normalize_inspector", source, output,
                "--confirm-complete"
            )

            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("nesting", result.stderr.lower())
            self.assertNotIn("Traceback", result.stderr)
            self.assertFalse(output.exists())

    def test_normalizer_escapes_untrusted_error_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "capture.json"
            output = root / "snapshot.json"
            source.write_text(json.dumps({
                "result": {"tools": [{
                    "name": "bad\x1b[31m",
                    "inputSchema": {},
                }]}
            }))

            result = self.run_command(
                "goosie_diff.normalize_inspector", source, output,
                "--confirm-complete"
            )

            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("Error:", result.stderr)
            self.assertNotIn("\x1b", result.stderr)
            self.assertIn("\\x1b", result.stderr)
            self.assertFalse(output.exists())
