"""Check that each setup choice has its own valid terminal icon."""
import unittest

from scripts.app_icons import APP_ICONS
from scripts.pixel_art import icon_frames
from scripts.ghost import COLORS, frame
from setup import MODULES


class PixelArtTest(unittest.TestCase):
    def test_each_setup_choice_has_a_distinct_icon(self):
        self.assertEqual(set(APP_ICONS), set(MODULES))
        full = set()
        compact = set()
        for module in MODULES:
            with self.subTest(module=module):
                large, small, palette = icon_frames(module)
                self.assertEqual([len(row) for row in large], [16] * 16)
                self.assertEqual([len(row) for row in small], [6] * 6)
                self.assertLessEqual(set("".join(large + small)), set(palette))
                self.assertIn("a", "".join(large + small))
                self.assertNotIn(large, full)
                self.assertNotIn(small, compact)
                full.add(large)
                compact.add(small)

    def test_headphone_ghost_poses_animate_inside_a_fixed_area(self):
        for mood in ("idle", "typing", "happy", "error"):
            frames = {frame(mood, step) for step in range(12)}
            self.assertGreater(len(frames), 1, mood)
            for sprite in frames:
                self.assertEqual([len(row) for row in sprite], [22] * 20)
                self.assertLessEqual(set("".join(sprite)), set(COLORS))
        self.assertEqual(len({frame(mood, 0) for mood in ("idle", "happy", "typing", "error")}), 4)
        self.assertEqual([len(row) for row in frame("idle", 0, small=True)], [11] * 6)
