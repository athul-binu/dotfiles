"""Exercise the public installer commands in temporary home directories."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SetupTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.target = Path(directory.name) / "test home"

    def run_setup(self, answers="", *options):
        return subprocess.run(
            [sys.executable, "-B", ROOT / "setup.py", "--target", self.target, *options],
            input=answers, text=True, capture_output=True, timeout=5,
        )

    def test_existing_installer_can_preview_every_file(self):
        result = subprocess.run(
            [ROOT / "install.sh", "--target", self.target, "all"],
            capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(".config/htop/htoprc", result.stdout)
        self.assertFalse(self.target.exists())

    def test_listing_describes_modules_and_creates_nothing(self):
        result = self.run_setup("", "--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in ("Ghostty", "Starship", "Vicinae", "ZyntaxAI"):
            self.assertIn(name, result.stdout)
        self.assertFalse(self.target.exists())

    def test_preview_and_cancellation_leave_no_files(self):
        result = self.run_setup("ghostty, starship\nn\n", "--plain")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(".config/ghostty/config", result.stdout)
        self.assertIn(".config/starship.toml", result.stdout)
        self.assertFalse(self.target.exists())

    def test_confirm_only_restores_selected_modules_and_keeps_user_files(self):
        existing = self.target / ".config/ghostty/config"
        existing.parent.mkdir(parents=True)
        existing.write_text("do not replace")
        result = self.run_setup("ghostty, cursor\ny\n", "--plain")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(existing.read_text(), "do not replace")
        self.assertTrue((existing.parent / "themes/Abyssal Trench").is_file())
        self.assertFalse((self.target / ".config/starship.toml").exists())
        editor = json.loads((self.target / ".config/Cursor/User/settings.json").read_text())
        self.assertEqual(editor["terminal.external.linuxExec"], str(self.target / ".local/bin/ghostty-cwd"))

    def test_invalid_choice_and_end_of_input_are_safe(self):
        result = self.run_setup("999, ghostty\n", "--plain")
        self.assertIn("Unknown", result.stdout)
        self.assertFalse(self.target.exists())

    def test_plain_profile_search_and_edits_review_only_available_files(self):
        result = self.run_setup("/git\n-shell\nreview\ny\n", "--plain", "--profile", "minimal")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Estimated download  0 B", result.stdout)
        self.assertIn("100%", result.stdout)
        self.assertTrue((self.target / ".config/starship.toml").is_file())
        self.assertFalse((self.target / ".zshrc").exists())

    def test_plain_invalid_edit_does_not_confirm_previous_selection(self):
        result = self.run_setup("minimal\n+incorrect\nq\n", "--plain")
        self.assertIn("Unknown selection", result.stdout)
        self.assertNotIn("Apply this plan?", result.stdout)
        self.assertFalse(self.target.exists())

    def test_external_symlink_blocks_entire_plan(self):
        self.target.mkdir()
        outside = self.target.parent / "outside"
        outside.mkdir()
        (self.target / ".config").symlink_to(outside, target_is_directory=True)
        result = self.run_setup("ghostty\ny\n", "--plain")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Destination points outside the target', result.stderr)
        self.assertFalse((self.target / ".local/bin/ghostty-cwd").exists())
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
