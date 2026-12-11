"""Curses screens shared by the picker, startup scan and installation feedback."""
from concurrent.futures import ThreadPoolExecutor
import curses
import os
import textwrap
from time import monotonic, sleep

from scripts.ghost import Ghost, tick
from scripts.pixel_art import PixelArt


def palette():
    # Match the cyan, lavender and apricot in the Starship divider.
    plain = {"focus": curses.A_REVERSE, "mint": curses.A_BOLD, "violet": curses.A_BOLD,
             "gold": curses.A_BOLD, "muted": curses.A_NORMAL, "text": curses.A_NORMAL}
    if not curses.has_colors() or os.environ.get("NO_COLOR"):
        return plain
    curses.start_color()
    if curses.COLORS < 256:
        return plain
    try:
        curses.use_default_colors()
    except curses.error:
        return plain
    colors = {}
    for index, (role, fg, bg) in enumerate([
        ("mint", 86, -1), ("violet", 141, -1), ("gold", 215, -1),
        ("muted", 109, -1), ("text", -1, -1), ("focus", 231, 24),
    ], 1):
        curses.init_pair(index, fg, bg)
        colors[role] = curses.color_pair(index)
    return colors


class Screen:
    def __init__(self, window, colors):
        self.window = window
        self.colors = colors
        self.art = PixelArt(bool(colors["text"]))
        self.ghost = Ghost(self.art)
        self.height, self.width = window.getmaxyx()

    def clear(self):
        self.height, self.width = self.window.getmaxyx()
        self.window.erase()

    def put(self, y, x, value, color="text", bold=False):
        available = self.width - x - 1
        if available < 1 or not 0 <= y < self.height:
            return
        value = str(value).expandtabs(2)
        if len(value) > available:
            value = value[:available - 1] + "…"
        try:
            self.window.addstr(y, x, value, self.colors[color] | (curses.A_BOLD if bold else 0))
        except curses.error:
            # The terminal can resize between measuring and drawing.
            pass

    def center(self, y, value, color="text", bold=False):
        self.put(y, max(0, (self.width - len(value)) // 2), value, color, bold)

    def bar(self, y, fraction):
        width = max(0, min(44, self.width - 12))
        left = (self.width - width) // 2
        count = min(width, int(width * fraction))
        self.put(y, left, "━" * count, "mint")
        self.put(y, left + count, "─" * (width - count), "muted")

    def scene(self, mood, *, slide=0):
        self.clear()
        if self.height < 18 or self.width < 52:
            return max(0, self.height // 2 - 2)
        top = (self.height - 16) // 2
        middle = self.width // 2
        self.ghost.draw(self.window, top, middle - 11 - slide, mood)
        star = "✦" if tick() % 5 < 2 else "·"
        if slide < 7:
            self.put(top + 3, middle - 19, star, "violet")
        self.put(top + 6, middle + 17, star, "gold")
        return top + 10


def init_screen(window):
    window.keypad(True)
    curses.set_escdelay(40)
    try:
        curses.curs_set(0)
    except curses.error:
        pass
    return Screen(window, palette())


def startup(window, scan, config_only):
    """Run read-only detection during the intro. Forward the first navigation key."""
    screen = init_screen(window)
    window.timeout(55)
    start = monotonic()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(scan)
        while True:
            elapsed = monotonic() - start
            if elapsed >= 1.35 and future.done():
                break
            slide = round(12 * max(0, 1 - elapsed / .6) ** 2)
            row = screen.scene("idle", slide=slide)
            title = "dotfiles"[:int(elapsed * 12) + 1]
            cursor = "█" if elapsed < .9 or tick() % 4 < 2 else " "
            screen.put(row, max(0, (screen.width - 11) // 2), f"❯ {title}{cursor}", "mint", True)
            message = "Reading configuration" if config_only else "Checking installed tools"
            screen.center(row + 2, "Ready" if future.done() else message, "muted")
            screen.center(row + 4, "Esc  Skip animation", "violet")
            window.refresh()
            try:
                key = window.get_wch()
            except curses.error:
                continue
            if key == curses.KEY_RESIZE:
                continue
            if key != "\x1b":
                if isinstance(key, int):
                    curses.ungetch(key)
                else:
                    curses.unget_wch(key)
            break
        return future.result()


def show_work(progress, operation, path=None, size=None):
    """Animate quiet checks and transfers only. Interactive commands own the terminal."""
    def display(window):
        screen = init_screen(window)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(operation)
            while True:
                row = screen.scene("typing")
                screen.center(row, progress.current, "mint", True)
                fraction = progress.completed / max(1, progress.total)
                label = f"{progress.completed} / {progress.total} steps complete"
                if path is not None and size:
                    try:
                        received = path.stat().st_size
                    except FileNotFoundError:
                        received = 0
                    fraction = min(1, received / size)
                    label = f"{received / 1e6:.1f} / {size / 1e6:.1f} MB"
                screen.bar(row + 2, fraction)
                screen.center(row + 4, label, "violet")
                window.refresh()
                if future.done():
                    return future.result()
                sleep(.12)
                curses.update_lines_cols()
                if (curses.LINES, curses.COLS) != window.getmaxyx():
                    curses.resizeterm(curses.LINES, curses.COLS)

    return curses.wrapper(display)


def finish(window, progress, error=None):
    screen = init_screen(window)
    window.timeout(165)
    offset = 0
    details = False
    results = list(progress.results())
    while True:
        if details:
            screen.clear()
            screen.put(1, 2, "Setup results", "mint", True)
            height = max(1, screen.height - 6)
            offset = max(0, min(offset, len(results) - height))
            for i, (label, name) in enumerate(results[offset:offset + height]):
                role = {"Failed": "gold", "Skipped": "muted"}.get(label, "mint")
                screen.put(i + 3, 2, label, role)
                screen.put(i + 3, 14, name)
            hint = "↑↓ Scroll   D Back"
        else:
            row = screen.scene("error" if error else "happy")
            screen.center(row, "Setup stopped" if error else "Setup complete", "gold" if error else "mint", True)
            screen.center(row + 1, progress.summary())
            screen.center(row + 2, f"Copied {len(progress.copied)} files   ·   "
                          f"Processed {len(progress.extensions)} extensions", "muted")
            hint = "D Details"
            if error:
                lines = textwrap.wrap(f"{progress.current} · {error}", max(1, screen.width - 6))
                height = max(1, screen.height - row - 5)
                offset = max(0, min(offset, len(lines) - height))
                for i, line in enumerate(lines[offset:offset + height]):
                    screen.center(row + 3 + i, line, "gold")
                if len(lines) > height:
                    hint += "   ↑↓ Scroll"
        screen.center(screen.height - 2, hint + "   Enter Close", "violet")
        window.refresh()
        try:
            key = window.get_wch()
        except curses.error:
            continue
        if key in ("d", "D") or (details and key == "\x1b"):
            details = not details
            offset = 0
        elif key in ("\n", "\r", "\x1b", "q", "Q", curses.KEY_ENTER):
            return
        elif key in (curses.KEY_DOWN, "j"):
            offset += 1
        elif key in (curses.KEY_UP, "k"):
            offset -= 1
