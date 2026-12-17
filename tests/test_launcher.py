import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import launcher


class LauncherTests(unittest.TestCase):
    def test_prefers_plugin_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / ".venv" / "Scripts" / "python.exe"
            candidate.parent.mkdir(parents=True)
            candidate.touch()
            self.assertEqual(launcher.environment_python(root), candidate)

    def test_missing_setup_reports_actionable_error(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(launcher, "find_spec", return_value=None):
                with self.assertRaisesRegex(FileNotFoundError, "scripts/setup.py"):
                    launcher.environment_python(Path(directory))


if __name__ == "__main__":
    unittest.main()
