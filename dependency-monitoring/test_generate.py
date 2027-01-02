import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from generate import HEADER, LOCK_FILES, MANIFEST, render_manifest

HASH = "a" * 64
SCRIPT = Path(__file__).resolve().with_name("generate.py")


def pin(name, version="1.2.3"):
    return f"{name}=={version} --hash=sha256:{HASH}\n"


class MonitoringTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / MANIFEST.parent).mkdir()
        shutil.copyfile(SCRIPT, self.root / MANIFEST.parent / SCRIPT.name)
        for filename in LOCK_FILES:
            (self.root / filename).write_text(pin("Example_Package"), encoding="utf-8")

    def run_generator(self, option):
        return subprocess.run(
            [sys.executable, "-I", str(self.root / MANIFEST.parent / SCRIPT.name), option],
            cwd=self.root, capture_output=True, text=True, check=False,
        )

    def test_normalized_sorted_deduplicated_pins(self):
        (self.root / LOCK_FILES[0]).write_text(
            "# comment\n\n" + pin("Zebra") + pin("example.package") + pin("alpha"),
            encoding="utf-8",
        )
        self.assertEqual(
            render_manifest(self.root),
            HEADER + "alpha==1.2.3\nexample-package==1.2.3\nzebra==1.2.3\n",
        )

    def test_conflicting_platform_versions(self):
        (self.root / LOCK_FILES[0]).write_text(pin("example-package", "2.0"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            render_manifest(self.root)

    def test_duplicate_name_in_one_lock(self):
        (self.root / LOCK_FILES[0]).write_text(
            pin("example-package") + pin("Example_Package"), encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            render_manifest(self.root)

    def test_missing_or_extra_lock(self):
        path = self.root / LOCK_FILES[0]
        path.unlink()
        with self.assertRaisesRegex(ValueError, "missing="):
            render_manifest(self.root)
        path.write_text(pin("example-package"), encoding="utf-8")
        (self.root / "requirements-extra.lock").write_text(pin("extra"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unexpected="):
            render_manifest(self.root)

    def test_empty_lock(self):
        (self.root / LOCK_FILES[0]).write_text("# empty\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "empty lock"):
            render_manifest(self.root)

    def test_unsupported_entries(self):
        for entry in ("package>=1", "package==1.2", "package==1 --hash=sha256:bad",
                      "-r extra.txt", "--index-url https://example.invalid"):
            with self.subTest(entry=entry):
                (self.root / LOCK_FILES[0]).write_text(entry + "\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "unsupported lock entry"):
                    render_manifest(self.root)

    def test_write_check_and_detect_drift_without_mutating(self):
        path = self.root / MANIFEST
        self.assertNotEqual(self.run_generator("--check").returncode, 0)
        self.assertFalse(path.exists())
        self.assertEqual(self.run_generator("--write").returncode, 0)
        self.assertEqual(self.run_generator("--check").returncode, 0)
        original = path.read_bytes()
        # Change one unique package, not the shared cross-platform pin.
        (self.root / LOCK_FILES[0]).write_text(
            pin("example-package") + pin("added"), encoding="utf-8"
        )
        self.assertNotEqual(self.run_generator("--check").returncode, 0)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(self.run_generator("--write").returncode, 0)
        self.assertEqual(self.run_generator("--check").returncode, 0)
        self.assertIn(b"added==1.2.3\n", path.read_bytes())


if __name__ == "__main__":
    unittest.main()
