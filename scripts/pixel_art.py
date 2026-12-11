"""Render setup icons with two pixels per terminal cell."""
import curses
from functools import lru_cache
from itertools import groupby

from scripts.app_icons import APP_ICONS, PALETTES


GLYPH_SIZE = 12
FRAME_COLORS = {" ": -1, ".": 234, "b": 236, "e": 60, "d": 238}


@lru_cache(maxsize=None)
def icon_frames(module):
    """Return the framed icon, compact motif, and palette for a menu choice."""
    color, motif = APP_ICONS[module]
    rows = motif.split()
    offset = (GLYPH_SIZE - len(rows)) // 2
    assert len(rows) <= GLYPH_SIZE and all(len(row) <= GLYPH_SIZE for row in rows), module
    glyph = tuple(
        rows[y - offset].center(GLYPH_SIZE, ".") if offset <= y < offset + len(rows)
        else "." * GLYPH_SIZE
        for y in range(GLYPH_SIZE)
    )
    full = (
        "  eeeeeeeeeeee  ",
        " ebbbbbbbbbbbbe ",
        *(f"eb{row}be" for row in glyph),
        " dbbbbbbbbbbbbd ",
        "  dddddddddddd  ",
    )
    compact = tuple(
        "".join(
            next((tone for tone in "ahs" if any(tone in row[x:x + 2] for row in glyph[y:y + 2])), " ")
            for x in range(0, GLYPH_SIZE, 2)
        )
        for y in range(0, GLYPH_SIZE, 2)
    )
    return full, compact, {**FRAME_COLORS, **dict(zip("ahs", PALETTES[color]))}


class PixelArt:
    def __init__(self, color):
        self.color = color
        self.pairs = {}
        self.images = {}

    def attribute(self, foreground, background):
        if not self.color or foreground == -1:
            return curses.A_NORMAL
        pair = (foreground, background)
        if pair not in self.pairs:
            # The menu's palette uses pairs 1 through 6.
            number = 7 + len(self.pairs)
            if number >= curses.COLOR_PAIRS:
                return curses.A_NORMAL
            curses.init_pair(number, foreground, background)
            self.pairs[pair] = curses.color_pair(number)
        return self.pairs[pair]

    def render(self, bitmap, palette):
        rows = []
        for upper, lower in zip(bitmap[::2], bitmap[1::2]):
            cells = []
            for top, bottom in zip(upper, lower):
                fg, bg = palette[top], palette[bottom]
                if fg == bg:
                    glyph, bg = (" " if fg == -1 else "█"), -1
                elif fg == -1:
                    glyph, fg, bg = "▄", bg, -1
                else:
                    glyph = "▀"
                cells.append((glyph, self.attribute(fg, bg)))
            rows.append([
                ("".join(glyph for glyph, _ in run), attr)
                for attr, run in groupby(cells, key=lambda cell: cell[1])
            ])
        return len(bitmap[0]), rows

    def image(self, module, compact):
        key = (module, compact)
        if key not in self.images:
            full, small, palette = icon_frames(module)
            if not self.color:
                palette = {tone: 7 if tone in "ahs" else -1 for tone in palette}
            self.images[key] = self.render(small if compact else full, palette)
        return self.images[key]

    def draw(self, window, module, y, x, *, compact=False):
        self.paint(window, self.image(module, compact), y, x)

    def paint(self, window, image, y, x):
        for offset, runs in enumerate(image[1]):
            column = x
            for text, attr in runs:
                try:
                    window.addstr(y + offset, column, text, attr)
                except curses.error:
                    # The terminal can resize between measuring and drawing.
                    return
                column += len(text)

    def draw_in_pane(self, window, module, top, bottom, left, right):
        width, rows = self.image(module, False)
        if bottom - top >= len(rows) and right - left >= width:
            self.draw(window, module, top + (bottom - top - len(rows)) // 2,
                      left + (right - left - width) // 2)
        else:
            width, _ = self.image(module, True)
            self.draw(window, module, 4, right - width, compact=True)
