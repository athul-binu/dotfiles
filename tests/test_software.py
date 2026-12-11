"""Offline checks for the software plan and its install / restore boundary."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from scripts import downloads, gnome, install, software


class SoftwareTests(unittest.TestCase):
    def test_review_reuses_software_and_shares_fonts(self):
        pending = software.plan_jobs({"ghostty", "starship"}, {"ghostty", "curl", "fontconfig"})
        self.assertEqual(pending, ["font-geist-nf", "starship"])
        self.assertEqual(software.plan_jobs({"ghostty"}, {"ghostty", "font-geist-nf"}), [])

    def test_user_requested_options_are_available(self):
        output = subprocess.check_output([sys.executable, "-B", install.ROOT / "setup.py", "--list"], text=True)
        for name in ("QuickBuds", "SourceGit", "uv", "CLI Essentials", "Blur My Shell", "Open Bar", "Maple Mono NF"):
            self.assertIn(name, output)

    def test_cli_essentials_deduplicates_existing_tools(self):
        commands = {"batcat", "rg", "eza", "fzf", "zoxide"}
        with patch.object(software.shutil, "which", return_value=None), \
             patch.object(software, "on_path", side_effect=commands.__contains__):
            detected = software.detect()
        self.assertEqual(software.plan_jobs({"cli-essentials"}, detected), ["fd-find"])

    def test_cli_essentials_installs_tools_without_shell_files(self):
        plan = software.make_plan(install.read_manifest(), {"cli-essentials"}, Path.home(), set())
        self.assertCountEqual(plan.jobs, ["bat", "fd-find", "ripgrep", "curl", "eza", "fzf", "zoxide"])
        self.assertFalse(plan.files)
        self.assertFalse(plan.extensions)

    def test_shell_and_cli_essentials_share_tools(self):
        combined = software.plan_jobs({"shell", "cli-essentials"}, set())
        for key in ("curl", "eza", "fzf", "zoxide"):
            self.assertEqual(combined.count(key), 1, key)
        self.assertEqual(software.plan_jobs({"cli-essentials"}, {"bat", "fd-find", "ripgrep", "curl", "fzf"}),
                         ["eza", "zoxide"])

    def test_one_module_skips_existing_app_and_font(self):
        self.assertEqual(software.plan_jobs({"cursor"}, {"cursor", "font-maple"}), [])
        self.assertEqual(software.plan_jobs({"cursor"}, {"cursor", "fontconfig", "curl"}), ["font-maple"])

    def test_selected_extensions_and_settings_are_scoped(self):
        keys = gnome.extension_settings("hidetopbar")
        self.assertIn("enable-intellihide", keys)
        self.assertNotIn("cursor-theme", keys)
        self.assertNotIn("custom-keybindings", keys)
        self.assertNotIn("openbar", keys)

    def test_no_install_or_extension_activation_for_sandbox_targets(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "scratch"
            result = subprocess.run(
                [sys.executable, "-B", install.ROOT / "setup.py", "--target", target, "--plain"],
                input="all\ny\n", capture_output=True, text=True, timeout=8,
                env={"PATH": "/nonexistent", "LC_ALL": "C.UTF-8"},
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            prefs = json.loads((target / ".config/quickbuds/settings.json").read_text())
            self.assertEqual(set(prefs), {"palette_auto", "style"})
            self.assertTrue((target / ".config/SourceGit/preference.json").exists())

    def test_bad_download_fails_before_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            def corrupt(_url, destination):
                destination.write_bytes(b"damaged archive")
            with patch.object(downloads, "fetch", side_effect=corrupt):
                with self.assertRaisesRegex(ValueError, "checksum"):
                    downloads.download("uv", output)
            self.assertFalse((output / "uv").exists())

    def test_config_waits_for_installation_and_unverified_apps_stop_restore(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            files = install.plan_restore(install.read_manifest(), {"ghostty"}, target)
            selection = software.Plan(files, ["ghostty"], [])
            with patch.object(software, "install_jobs", side_effect=OSError("download failed")):
                with self.assertRaises(OSError):
                    software.apply(selection, target)
            self.assertFalse(list(target.iterdir()))

    def test_unverified_download_stops_before_copying_configs(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)
            files = install.plan_restore(install.read_manifest(), {"sourcegit"}, target)
            selection = software.Plan(files, ["sourcegit"], [])
            with patch.object(software, "detect", return_value=set()), \
                 patch.object(software, "install_download"), \
                 patch.object(Path, "home", return_value=target):
                with self.assertRaisesRegex(ValueError, "sourcegit"):
                    software.apply(selection, target)
            self.assertFalse((target / ".config/SourceGit/preference.json").exists())

    def test_cli_tools_are_selectable_when_they_have_no_dotfiles(self):
        with tempfile.TemporaryDirectory() as folder:
            ready = {"nodejs", "npm", "curl"}
            plan = software.make_plan([], {"uv", "rex", "lunel"}, Path(folder), ready)
            self.assertEqual(set(plan.jobs), {"uv", "rex", "lunel"})
            self.assertTrue(plan.actionable)
            self.assertFalse(plan.files)

    def test_required_app_is_present_but_missing_font_still_installs(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            dest = target / ".config/vicinae/settings.json"
            dest.parent.mkdir(parents=True)
            dest.write_text("original")
            plan = software.make_plan(install.read_manifest(), {"vicinae"}, target,
                                      {"vicinae", "curl", "fontconfig"})
            self.assertEqual(plan.jobs, ["font-geist"])
            self.assertTrue(plan.actionable)
            with patch.object(software, "install_jobs"):
                software.apply(plan, target)
            self.assertEqual(dest.read_text(), "original")

    def test_extension_merge_preserves_existing_preferences(self):
        writes = []
        with patch.object(gnome.subprocess, "check_output", return_value="[/]\nenable-intellihide=true\n"), \
             patch.object(gnome.subprocess, "run", side_effect=lambda args, **kw: writes.append((args, kw["input"]))):
            gnome.merge_settings("hidetopbar")
        self.assertEqual(writes[0][0][-1], "/org/gnome/shell/extensions/hidetopbar/")
        self.assertNotIn("enable-intellihide", writes[0][1])
        self.assertIn("show-in-overview", writes[0][1])

    def test_recheck_prevents_installing_an_app_that_appeared_during_review(self):
        with patch.object(software, "detect", return_value={"sourcegit", "git"}), \
             patch.object(software, "install_download") as download:
            software.install_jobs(["sourcegit"])
            download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
