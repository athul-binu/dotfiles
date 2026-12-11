"""Exercise the interactive picker and its offline review without installing software."""
from contextlib import redirect_stdout
import curses
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch

import setup
from scripts import install, screens, software


class PickerTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.target = Path(tmp.name)
        self.names = list(setup.MODULES)

    def run_menu(self, keys, names=None, ready=None):
        window = MagicMock()
        window.getmaxyx.return_value = (24, 80)
        window.get_wch.side_effect = keys
        with patch.object(software, "apt_sizes", return_value={}), \
                patch.object(setup, "palette", return_value=dict.fromkeys(
                ["mint", "gold", "violet", "focus", "muted", "text"], 0)), \
                patch.object(setup.curses, "set_escdelay"), patch.object(setup.curses, "curs_set"):
            menu = setup.Menu(window, install.read_manifest(), names or self.names, self.target, ready)
            result = menu.run()
        return menu, result

    def test_search_keeps_hidden_selections_and_handles_no_matches(self):
        keys = [" ", "/", *"zzz", "\x1b", "/", *"quickbuds", "\n", "a", "\x1b", "\n", "y"]
        menu, result = self.run_menu(keys, ready=set())
        self.assertEqual(menu.selected, {"ghostty", "quickbuds"})
        self.assertEqual({a.module for a in result.files}, menu.selected)

    def test_profile_editing_and_back_do_not_apply(self):
        menu, result = self.run_menu(["p", "j", "\n", " ", "\n", "\x1b", "q"])
        self.assertEqual(menu.selected, setup.profiles(self.names)["Minimal"] - {"ghostty"})
        self.assertIsNone(result)
        self.assertFalse(list(self.target.iterdir()))

    def test_project_links_cover_all_modules_and_open_only_on_request(self):
        self.assertEqual(set(setup.LINKS), set(setup.MODULES))
        self.assertEqual([title for title, _ in setup.LINKS["cli-essentials"]],
                         ["bat", "fd", "ripgrep", "eza", "fzf", "zoxide"])
        with patch.object(setup.webbrowser, "open_new_tab") as browser:
            self.run_menu(["r", "j", "\n", "\x1b", "q"], names=["cli-essentials"], ready=set())
        browser.assert_called_once_with("https://github.com/sharkdp/fd")

    def test_profiles_respect_config_only_availability(self):
        names = ["ghostty", "git", "audio"]
        choices = setup.profiles(names)
        self.assertEqual(choices["Full"], set(names))
        self.assertEqual(choices["Custom"], set())
        self.assertEqual(choices["Developer"], {"ghostty", "git"})
        self.assertEqual(choices["Desktop"], {"audio"})
        self.assertIn("cli-essentials", setup.profiles(self.names)["Developer"])

    def test_search_uses_descriptions_and_module_ids(self):
        for query in ("RIPGREP", "eza", "fzf", "zoxide"):
            self.assertIn("cli-essentials", setup.matches(self.names, query))
        self.assertEqual(setup.matches(self.names, "font-geist-nf"), ["font-geist-nf"])

    def test_short_queries_match_commands_not_word_fragments(self):
        for term, expected in (("gh", ["git"]), ("rg", ["cli-essentials"]),
                               ("fzf", ["shell", "cli-essentials"]), ("ls", ["shell", "cli-essentials"])):
            self.assertEqual(setup.matches(self.names, term), expected)
        self.assertEqual(setup.matches(self.names, "github gh"), ["git"])

    def test_manual_selection_survives_custom_and_switching_profiles(self):
        menu, _ = self.run_menu([" ", "p", "\n", "q"])
        self.assertEqual(menu.selected, {"ghostty"})
        menu, _ = self.run_menu([" ", "p", "j", "\n", "p", "k", "\n", "q"])
        self.assertEqual(menu.selected, {"ghostty"})

    def test_selected_only_updates_and_search_arrows_move_immediately(self):
        keys = ["/", *"eza", curses.KEY_DOWN, " ", "\x1b", "s", "q"]
        menu, _ = self.run_menu(keys, ready=set())
        self.assertEqual(menu.visible, ["cli-essentials"])
        menu, _ = self.run_menu([" ", "s", " ", "q"])
        self.assertEqual(menu.visible, [])
        self.assertFalse(menu.selected)

    def test_fold_help_and_select_all_preserve_hidden_choices(self):
        menu, _ = self.run_menu([" ", curses.KEY_LEFT, "?", "\x1b", "a", "q"])
        self.assertIn("ghostty", menu.selected)
        self.assertNotIn("starship", menu.selected)
        self.assertIn("vicinae", menu.selected)
        menu, _ = self.run_menu([curses.KEY_LEFT, curses.KEY_RIGHT, "q"])
        self.assertIn("ghostty", menu.visible)

    def test_shared_requirement_explains_both_parents_and_size(self):
        ready = {"ghostty", "starship", "curl", "fontconfig"}
        plan = software.make_plan([], {"ghostty", "starship"}, self.target, ready)
        rows = list(setup.review_rows(plan, self.target, {}))
        self.assertEqual(len(rows), 1)
        self.assertIn("Ghostty", rows[0][1])
        self.assertIn("Starship", rows[0][1])
        self.assertIn("MB", rows[0][1])

    def test_size_counts_shared_assets_once_and_skips_installed_extensions(self):
        jobs = software.plan_jobs({"ghostty", "starship"}, {"curl", "fontconfig"})
        expected = sum(software.ASSETS[k]["bytes"] for k in ("ghostty", "starship", "font-geist-nf"))
        self.assertEqual(software.download_size(jobs, [], {}), (expected, 0))
        total, unknown = software.download_size(["quickbuds", "bat", "lunel"], ["openbar"], {"bat": 50})
        self.assertEqual(unknown, 1)
        self.assertEqual(total, 50 + sum(software.ASSETS[k]["bytes"] for k in
                                       ("quickbuds", "quickbuds-installer", "openbar")))
        self.assertEqual(setup.estimate([], ["openbar"], {"openbar"}, {}), "0 B")
        self.assertIn("unknown", setup.estimate(["bat"], [], set(), {}))

    def test_apt_metadata_is_optional_and_handles_missing_packages(self):
        output = "Package: bat\nInstalled-Size: 90\nSize: 32\n\nPackage: fd-find\nSize: 9\n"
        with patch.object(software.subprocess, "run", return_value=MagicMock(stdout=output)):
            self.assertEqual(software.apt_sizes(["bat", "fd-find"]), {"bat": 32, "fd-find": 9})
        with patch.object(software.subprocess, "run", side_effect=OSError):
            self.assertEqual(software.apt_sizes(["bat"]), {})

    def test_startup_forwards_navigation_and_consumes_skip(self):
        window = MagicMock()
        window.get_wch.side_effect = ["p", "\x1b"]
        with patch.object(screens, "init_screen") as init, patch.object(curses, "unget_wch") as replay:
            init.return_value.width = 80
            init.return_value.scene.return_value = 10
            for _ in range(2):
                self.assertEqual(screens.startup(window, lambda: (None, {}), True), (None, {}))
            replay.assert_called_once_with("p")

    def test_picker_status_and_size_reflect_missing_requirements(self):
        ready = {"ghostty", "fontconfig", "curl", "uv"}
        menu, _ = self.run_menu(["q"], ready=ready)
        self.assertEqual(menu.states["ghostty"], "Mixed")
        self.assertEqual(menu.states["uv"], "Ready")
        self.assertEqual(menu.states["starship"], "New")
        self.assertIn("MB", menu.estimates["ghostty"])
        self.assertEqual(menu.estimates["uv"], "0 B")

    def test_outcomes_include_skipped_tools_and_verified_installs(self):
        plan = software.make_plan([], {"cli-essentials"}, self.target,
                                  {"bat", "fd-find", "ripgrep", "fzf", "eza"})
        progress = software.Progress.for_plan(plan)
        with patch.object(software, "detect", side_effect=[set(), {"zoxide"}]), \
                patch.object(software, "apt_install"), redirect_stdout(StringIO()):
            software.apply(plan, self.target, progress)
        self.assertEqual(len(progress.skipped), 5)
        self.assertEqual(progress.installed, ["zoxide"])
        self.assertIn(("Installed", "zoxide"), list(progress.results()))
        self.assertEqual(progress.completed, progress.total)

    def test_progress_finishes_only_after_success(self):
        plan = software.Plan([], ["bat"], [])
        output = StringIO()
        with patch.object(software, "detect", side_effect=[set(), {"bat"}]), \
                patch.object(software, "apt_install"), redirect_stdout(output):
            software.apply(plan, self.target)
        self.assertIn("100%", output.getvalue())
        output = StringIO()
        with patch.object(software, "detect", return_value=set()), \
                patch.object(software, "apt_install"), redirect_stdout(output):
            with self.assertRaises(ValueError):
                software.apply(plan, self.target)
        self.assertNotIn("100%", output.getvalue())
