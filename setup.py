#!/usr/bin/env python3
"""Select Ubuntu applications, fonts, extensions and dotfiles."""
import argparse
import curses
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import textwrap

from scripts import install, software
from scripts.gnome import EXTENSIONS
from scripts.pixel_art import PixelArt


# Keys match the restore manifest or an install-only choice.
GROUPS = {
    "Terminal": {
        "ghostty": ("Ghostty", "Terminal with split panes and a quick terminal. Includes the Abyssal Trench theme, custom CSS and working-directory launcher."),
        "starship": ("Starship", "A two-line shell prompt showing the current directory, Git status and language versions in the Chroma Divider palette."),
        "shell": ("Zsh & Bash", "Startup files, eza aliases and integrations for Oh My Zsh, fzf, zoxide, NVM, Bun and Android SDK tools."),
        "tools": ("Terminal tools", "Monitor processes with htop, show system details with Neofetch and edit text with Micro."),
        "cli-essentials": ("CLI Essentials", "Read files with bat, find paths with fd, and search text with ripgrep. Ubuntu installs these as batcat, fdfind and rg."),
        "uv": ("uv", "Manage Python projects, virtual environments and tools. Includes the uvx command."),
    },
    "Desktop": {
        "quickbuds": ("QuickBuds", "Control paired earbuds and configure noise cancellation, equalizer and battery display. Restores only the app style and automatic palette."),
        "vicinae": ("Vicinae", "Keyboard launcher for apps and commands. Restores Catppuccin Mocha, snippet preferences and provider names."),
        "gtk": ("GTK appearance", "Apply the saved application colors and custom stylesheets for GTK 3 and GTK 4."),
        "gestures": ("Gestures & keys", "Touchégg gestures and XBindKeys shortcuts, including the Super + V shortcut for Diodon."),
        "audio": ("Bluetooth audio", "WirePlumber settings for Bluetooth audio codecs and automatic headset profile switching."),
    },
    "Development": {
        "sourcegit": ("SourceGit", "Graphical Git client for branches, history and diffs. Restores interface preferences without repository or account history."),
        "cursor": ("Cursor", "Editor preferences, GitHub Dark, Maple Mono and custom keybindings. Select Ghostty for the external terminal helper."),
        "vscode": ("VS Code", "Editor preferences, custom UI styling and keybindings. Select Ghostty for the external terminal helper."),
        "git": ("Git & GitHub CLI", "Global Git defaults, ignore rules, GitHub CLI preferences and a weekly commit report. Set your identity separately."),
        "zyntaxai": ("ZyntaxAI", "Review selected text with Ctrl + Shift + Space. Includes English proofreading and Codex Prompt personas."),
        "rex": ("Rex", "Superlogical terminal sessions across devices. Installs the user CLI. Start and pair your server separately."),
        "lunel": ("Lunel CLI", "Connect a mobile development session to this computer. Run lunel-cli when ready to pair."),
    },
    "Helpers & services": {
        "asus": ("ASUS notifier", "Show notifications when an ASUS laptop changes power profiles. Requires a supported platform profile."),
        "localsend": ("LocalSend", "Copy incoming LocalSend text and images to the X11 clipboard. Includes a Python helper and user service."),
        "macro-deck": ("Macro Deck", "Start a Cursor workspace task from Macro Deck. Set up the local extension and your project map separately."),
        "ollama": ("Ollama", "Local model server on port 11434. Installs the runtime and a user service. Download model weights separately."),
    },
    "GNOME extensions": {
        key: (name, description) for key, (name, _, description) in EXTENSIONS.items()
    },
    "Fonts": {
        key: (family, "Install this font family if missing. Apps that use it also select it automatically.")
        for key, family in software.FONTS.items()
    },
}
MODULES = {key: item for group in GROUPS.values() for key, item in group.items()}


def show_list(names):
    for heading, group in GROUPS.items():
        items = [key for key in group if key in names]
        if items:
            print(f"\n{heading.upper()}")
        for key in items:
            title, description = MODULES[key]
            print(f"  {names.index(key) + 1:2}. {title} ({key})")
            print(textwrap.fill(description, width=76, initial_indent="      ", subsequent_indent="      "))


def review_rows(plan, target):
    for job in plan.jobs:
        yield "Install", software.describe(job)
    for extension in plan.extensions:
        yield "GNOME", software.describe(extension)
    for action in plan.files:
        yield ("Keep" if action.keep else "Copy"), str(action.destination.relative_to(target))


def summary(plan):
    return (f"{len(plan.jobs)} installs   {len(plan.extensions)} extensions   "
            f"{plan.new_count} to copy   {len(plan.files) - plan.new_count} to keep")


def plain_menu(names, rows, target, ready):
    show_list(names)
    print(f"\nDestination  {target}")
    print("Configuration only" if ready is None else "Install missing software, then restore settings.")
    while True:
        answer = input("Choose numbers or names, all, or Enter to cancel > ").strip().lower()
        if answer in ("", "q", "quit"):
            return None
        if answer == "all":
            selected = set(names)
        else:
            choices = re.findall(r"[^,\s]+", answer)
            numbers = {str(i): name for i, name in enumerate(names, 1)}
            selected = {numbers.get(item, item) for item in choices}
            unknown = selected.difference(names)
            if unknown or not selected:
                print("Unknown selection. Choose from the list.")
                continue
        plan = software.make_plan(rows, selected, target, ready)
        print(summary(plan))
        for label, item in review_rows(plan, target):
            print(f"{label:8} {item}")
        if not plan.actionable:
            print("Everything selected is already present.")
            return None
        reply = input("Apply this plan? [y]es / [b]ack / [N]o > ").strip().lower()
        if reply in ("y", "yes"):
            return plan
        if reply not in ("b", "back"):
            return None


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


def scroll_offset(index, top, height, total):
    top = min(top, max(0, total - height))
    if index < top:
        return index
    if index >= top + height:
        return index - height + 1
    return top


class Menu:
    def __init__(self, window, rows, names, target, ready):
        self.window = window
        self.rows = rows
        self.names = names
        self.target = target
        self.ready = ready
        self.colors = palette()
        self.art = PixelArt(bool(self.colors["text"]))
        self.selected = set()
        self.cursor = 0
        self.top = 0
        self.review = None
        self.review_top = 0
        self.message = ""
        self.groups = [
            [heading, *(name for name in group if name in names)]
            for heading, group in GROUPS.items() if any(name in names for name in group)
        ]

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

    def header(self):
        self.put(1, 2, "◆ dotfiles", "mint", True)
        self.put(1, 15, "Ubuntu", "muted")
        title = "Choose modules" if self.review is None else "Review setup"
        self.put(1, self.width - len(title) - 2, title, "violet", True)
        for index, role in enumerate(["mint", "violet", "gold"]):
            start = 2 + (self.width - 4) * index // 3
            end = 2 + (self.width - 4) * (index + 1) // 3
            self.put(2, start, "━" * (end - start), role)

    def shortcuts(self, actions):
        x = 2
        for key, label in actions:
            self.put(self.height - 2, x, key, "mint", True)
            self.put(self.height - 2, x + len(key) + 1, label)
            x += len(key) + len(label) + 4

    def choose(self):
        active = self.names[self.cursor]
        divider = min(35, self.width // 2 - 2)
        height = self.height - 8
        items = []
        for group in self.groups:
            if items and height >= 22:
                items.append("")
            items.extend(group)
        index = items.index(active)
        self.top = scroll_offset(index, self.top, height, len(items))
        if index == self.top and index and items[index - 1] not in MODULES:
            self.top -= 1
        self.put(3, 2, f"{len(self.selected)} of {len(self.names)} selected", "mint", True)
        mode = "Configurations only" if self.ready is None else "Apps, fonts & settings"
        self.put(3, divider + 3, mode, "muted")
        for offset, item in enumerate(items[self.top:self.top + height]):
            y = 5 + offset
            if item not in MODULES:
                self.put(y, 3, item.upper(), "violet", True)
                continue
            checked = item in self.selected
            label = MODULES[item][0]
            mark = "[✓]" if checked else "[ ]"
            row = f"{'›' if item == active else ' '} {mark}  {label}"
            if len(row) > divider - 3:
                row = row[:divider - 4] + "…"
            role = "focus" if item == active else ("mint" if checked else "text")
            self.put(y, 2, row.ljust(divider - 3), role, item == active)

        for y in range(5, self.height - 3):
            self.put(y, divider, "│", "muted")
        x = divider + 3
        title, description = MODULES[active]
        self.put(5, x, title, "mint", True)
        lines = textwrap.wrap(description, self.width - x - 2)
        for i, line in enumerate(lines):
            self.put(7 + i, x, line)
        y = 8 + len(lines)
        files = [rel for module, _, rel in self.rows if module == active]
        details = []
        if self.ready is not None:
            jobs = software.plan_jobs({active}, self.ready)
            if active in EXTENSIONS:
                action = "Enable" if active in self.ready else "Install and enable"
                details.append((action + " · merge missing settings", "mint"))
            elif jobs:
                labels = [software.FONTS.get(job, job) for job in jobs]
                lines = textwrap.wrap("Install  " + ", ".join(labels), self.width - x - 2)
                details.extend((line, "mint") for line in lines)
            elif software.REQUIREMENTS.get(active) or active in software.FONTS:
                details.append(("Software already installed", "muted"))
        for rel in files:
            path = self.target / rel
            keep = path.exists() or path.is_symlink()
            details.append((("= " if keep else "+ ") + rel, "muted" if keep else "mint"))
        self.put(y, x, "SETUP", "gold", True)
        space = max(0, self.height - 4 - y)
        for i, (line, color) in enumerate(details[:space]):
            if i == space - 1 and len(details) > space:
                self.put(y + i + 1, x, f"+ {len(details) - i} more in review", "muted")
                break
            self.put(y + i + 1, x, line, color)
        show_selection = self.selected and y + len(details) < self.height - 7
        self.art.draw_in_pane(self.window, active, y + len(details) + 2,
                              self.height - (7 if show_selection else 4), x, self.width - 3)
        if show_selection:
            selected_paths = [self.target / rel for name, _, rel in self.rows if name in self.selected]
            kept = sum(path.is_symlink() or path.exists() for path in selected_paths)
            self.put(self.height - 6, x, "SELECTION", "violet", True)
            count = len(software.plan_jobs(self.selected, self.ready)) if self.ready is not None else 0
            extensions = len(self.selected.intersection(EXTENSIONS))
            self.put(self.height - 5, x, f"{count} installs   {len(selected_paths) - kept} new   {kept} kept")
            if extensions:
                self.put(self.height - 4, x, f"{extensions} GNOME extensions", "muted")
        status = self.message or f"+ new file   = keep existing     {self.cursor + 1}/{len(self.names)}"
        self.put(self.height - 3, 2, status, "gold" if self.message else "muted")
        self.shortcuts([("↑↓", "Move"), ("Space", "Toggle"), ("A", "All/none"),
                        ("Enter", "Review"), ("Q", "Quit")])

    def preview(self):
        self.put(3, 2, summary(self.review), "mint", True)
        self.put(4, 2, f"Destination  {self.target}", "muted")
        lines = []
        for label, item in review_rows(self.review, self.target):
            for i, part in enumerate(textwrap.wrap(item, self.width - 14, break_on_hyphens=False)):
                lines.append((label if i == 0 else "", part, label == "Keep"))
        height = self.height - 10
        self.review_top = min(max(0, self.review_top), max(0, len(lines) - height))
        for i, (label, path, keep) in enumerate(lines[self.review_top:self.review_top + height]):
            self.put(6 + i, 2, label, "gold" if label in ("Install", "GNOME") else ("muted" if keep else "mint"))
            self.put(6 + i, 11, path, "muted" if keep else "text")
        if len(lines) > height:
            self.put(self.height - 4, 2, f"Lines {self.review_top + 1}–{self.review_top + height} of {len(lines)}   ↑↓ Scroll", "muted")
        if self.review.actionable:
            note = "Install first, then copy missing files. APT may ask for sudo." if self.review.jobs else "Apply the changes shown above?"
            self.put(self.height - 3, 2, note, "gold", True)
            self.shortcuts([("Y", "Apply setup"), ("Esc", "Back"), ("Q", "Cancel")])
        else:
            self.put(self.height - 3, 2, "Everything selected is already present.", "gold", True)
            self.shortcuts([("Esc", "Back"), ("Q", "Close")])

    def run(self):
        self.window.keypad(True)
        curses.set_escdelay(40)
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        while True:
            self.height, self.width = self.window.getmaxyx()
            self.window.erase()
            small = self.width < 66 or self.height < 19
            if small:
                self.put(0, 0, "Resize to 66 × 19 or use --plain. Q quits.", "gold")
            else:
                self.header()
                if self.review is None:
                    self.choose()
                else:
                    self.preview()
            self.window.refresh()
            key = self.window.get_wch()
            if key in ("q", "Q"):
                return None
            if small:
                continue
            direction = {
                "k": -1, curses.KEY_UP: -1, "j": 1, curses.KEY_DOWN: 1,
                curses.KEY_NPAGE: self.height - 10, curses.KEY_PPAGE: 10 - self.height,
                curses.KEY_HOME: -10000, curses.KEY_END: 10000,
            }.get(key, 0)
            if self.review is not None:
                if key in ("y", "Y") and self.review.actionable:
                    return self.review
                if key in ("\x1b", "b", "B", curses.KEY_BACKSPACE):
                    self.review = None
                self.review_top += direction
                continue
            self.message = ""
            if key == "\x1b":
                return None
            if direction:
                self.cursor = min(len(self.names) - 1, max(0, self.cursor + direction))
            elif key == " ":
                self.selected.symmetric_difference_update([self.names[self.cursor]])
            elif key in ("a", "A"):
                self.selected = set() if len(self.selected) == len(self.names) else set(self.names)
            elif key in ("\n", "\r", curses.KEY_ENTER):
                if self.selected:
                    self.review = software.make_plan(self.rows, self.selected, self.target, self.ready)
                    self.review_top = 0
                else:
                    self.message = "Press Space to select a module first."


def main():
    parser = argparse.ArgumentParser(description="Review selected Ubuntu apps, fonts, GNOME extensions and settings before applying.")
    parser.add_argument("--target", type=Path, help="Alternate home directory (configuration files only)")
    parser.add_argument("--config-only", action="store_true", help="Skip software and GNOME changes")
    parser.add_argument("--list", action="store_true", help="List modules with descriptions and exit")
    parser.add_argument("--plain", action="store_true", help="Use a numbered text menu")
    args = parser.parse_args()
    rows = install.read_manifest()
    available = {module for module, _, _ in rows}
    config_only = args.config_only or args.target is not None
    if not config_only:
        available.update(software.REQUIREMENTS)
        available.update(software.FONTS)
        available.update(EXTENSIONS)
    unknown = available.difference(MODULES)
    if unknown:
        parser.error("Add menu descriptions for: " + ", ".join(sorted(unknown)))
    names = [name for name in MODULES if name in available]
    if not names:
        parser.error("No modules in install.tsv")
    if args.list:
        show_list(names)
        return
    target = install.resolve_target(args.target or Path.home())
    ready = None if config_only else software.detect()
    size = shutil.get_terminal_size()
    use_plain = (args.plain or not sys.stdin.isatty() or not sys.stdout.isatty()
                 or os.getenv("TERM", "dumb") == "dumb" or size.columns < 66 or size.lines < 19
                 or sys.stdout.encoding.lower() != "utf-8")
    if use_plain:
        plan = plain_menu(names, rows, target, ready)
    else:
        plan = curses.wrapper(lambda window: Menu(window, rows, names, target, ready).run())
    if plan:
        count = software.apply(plan, target)
        print(f"\nSetup complete. Copied {count} files and kept {len(plan.files) - count} existing paths.")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nSetup cancelled.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Setup stopped at {error.cmd[0]} (exit {error.returncode}). Fix the error above and rerun.")
    except (OSError, ValueError, curses.error) as error:
        sys.exit(str(error))
