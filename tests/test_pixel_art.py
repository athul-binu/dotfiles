"""Check that each setup choice has its own valid terminal icon."""
import unittest

from scripts.app_icons import APP_ICONS
from scripts.pixel_art import icon_frames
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
