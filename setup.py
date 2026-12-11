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
import webbrowser

from scripts import install, software
from scripts.gnome import EXTENSIONS
from scripts.screens import Screen, palette, startup, show_work, finish
from scripts.projects import project_links


# Keys match the restore manifest or an install-only choice.
GROUPS = {
    "Terminal": {
        "ghostty": ("Ghostty", "Terminal with split panes and a quick terminal. Includes the Abyssal Trench theme, custom CSS and working-directory launcher."),
        "starship": ("Starship", "A two-line shell prompt showing the current directory, Git status and language versions in the Chroma Divider palette."),
        "shell": ("Zsh & Bash", "Startup files, eza aliases and integrations for Oh My Zsh, fzf, zoxide, NVM, Bun and Android SDK tools."),
        "tools": ("Terminal tools", "Monitor processes with htop, show system details with Neofetch and edit text with Micro."),
        "cli-essentials": ("CLI Essentials", "View files with bat, list with eza, search with fd, ripgrep and fzf, and jump with zoxide. Ubuntu uses batcat, fdfind and rg."),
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
LINKS = project_links(MODULES)
MINIMAL = {"ghostty", "starship", "shell", "cli-essentials"}
PROFILE_MODULES = {
    "Custom": set(),
    "Minimal": MINIMAL,
    "Developer": MINIMAL | {"tools", "uv", "git", "sourcegit", "vscode", "cursor"},
    "Desktop": set(GROUPS["Desktop"]) | set(EXTENSIONS),
    "Full": set(MODULES),
}
GROUP_OF = {key: group for group, items in GROUPS.items() for key in items}
ENTER = ("\n", "\r", curses.KEY_ENTER)


def profiles(names):
    return {name: keys.intersection(names) for name, keys in PROFILE_MODULES.items()}


def search_text(key):
    title, description = MODULES[key]
    words = [key, title, description, GROUP_OF[key]]
    for package in software.REQUIREMENTS.get(key, ()):
        if package in software.FONTS:
            continue
        words.extend((package, software.CLI.get(package, package)))
        words.extend(software.ALTERNATE_COMMANDS.get(package, ()))
        if package == "eza":
            words.append("ls")
        if package == "zoxide":
            words.extend(("cd", "z"))
    return " ".join(words).casefold()


SEARCH_TEXT = {key: search_text(key) for key in MODULES}


def matches(names, query):
    terms = query.casefold().split()
    # Short commands such as gh or rg should match complete words only.
    patterns = []
    for term in terms:
        literal = re.escape(term)
        patterns.append(re.compile(rf"\b{literal}\b" if len(term) <= 2 else literal))
    return [key for key in names if all(pattern.search(SEARCH_TEXT[key]) for pattern in patterns)]


def estimate(jobs, extensions, ready, sizes):
    missing = set(extensions).difference(ready or ())
    total, unknown = software.download_size(jobs, missing, sizes)
    if not total:
        return f"{unknown} unknown" if unknown else "0 B"
    amount = float(total)
    for unit in ("B", "KB", "MB", "GB"):
        if amount < 1000:
            break
        amount /= 1000
    label = f"~{amount:.1f} {unit}"
    return f"{label} + {unknown} unknown" if unknown else label


def show_list(names, query=""):
    visible = matches(names, query)
    if not visible:
        print("No matches.")
    for heading, group in GROUPS.items():
        items = [key for key in group if key in visible]
        if items:
            print(f"\n{heading.upper()}")
        for key in items:
            title, description = MODULES[key]
            print(f"  {names.index(key) + 1:2}. {title} ({key})")
            print(textwrap.fill(description, width=76, initial_indent="      ", subsequent_indent="      "))
            for label, url in LINKS.get(key, ()):
                print(f"      {label}  {url}")


def review_rows(plan, target, sizes):
    """Break the total into unique downloads and identify their requesting modules."""
    for job in plan.jobs:
        size = estimate([job], [], None, sizes)
        item = f"{software.describe(job)} · {size}"
        parents = [MODULES[key][0] for key in plan.required_by.get(job, []) if key != job]
        if parents:
            item += " · for " + ", ".join(parents)
        yield "Install", item
    for extension in plan.extensions:
        size = estimate([], [extension], plan.present, sizes)
        yield "GNOME", f"{software.describe(extension)} · {size}"
    for action in plan.files:
        yield ("Keep" if action.keep else "Copy"), str(action.destination.relative_to(target))


def summary(plan):
    return (f"{len(plan.jobs)} installs   {len(plan.extensions)} extensions   "
            f"{plan.new_count} to copy   {len(plan.files) - plan.new_count} to keep")


def plain_menu(names, rows, target, ready, profile="Custom"):
    show_list(names)
    print(f"\nDestination  {target}")
    print("Configuration only" if ready is None else "Install missing software, then restore settings.")
    choices = profiles(names)
    print("Profiles  " + "  /  ".join(choices))
    print("Type /text to search, / to reset, or a profile to select its modules.")
    numbers = {str(i): name for i, name in enumerate(names, 1)}
    selected = choices[profile].copy()
    while True:
        if selected:
            print(f"{len(selected)} selected · " + ", ".join(key for key in names if key in selected))
            print("Use +name or -name to edit, or type review to continue.")
        answer = input("Numbers, names, profile, all, or Enter to cancel > ").strip().lower()
        if answer in ("", "q", "quit"):
            return None
        if answer.startswith("/"):
            show_list(names, answer[1:])
            continue
        if answer.title() in choices:
            selected = choices[answer.title()].copy()
            continue
        if answer == "all":
            selected = set(names)
        elif answer != "review":
            tokens = re.findall(r"[^,\s]+", answer)
            edit = answer.startswith(("+", "-"))
            keys = [token.lstrip("+-") if edit else token for token in tokens]
            keys = [numbers.get(key, key) for key in keys]
            if not keys or set(keys).difference(names):
                print("Unknown selection. Choose from the list.")
                continue
            if edit:
                for token, key in zip(tokens, keys):
                    if token.startswith("-"):
                        selected.discard(key)
                    else:
                        selected.add(key)
                choices["Custom"] = selected.copy()
                continue
            selected = set(keys)
            choices["Custom"] = selected.copy()
        if not selected:
            print("Choose a module first.")
            continue
        plan = software.make_plan(rows, selected, target, ready)
        print(summary(plan))
        sizes = software.apt_sizes(plan.jobs)
        size = estimate(plan.jobs, plan.extensions, ready, sizes)
        print(f"Estimated download  {size} (direct downloads only)")
        for label, item in review_rows(plan, target, sizes):
            print(f"{label:8} {item}")
        if not plan.actionable:
            print("Everything selected is already present.")
            return None
        reply = input("Apply this plan? [y]es / [b]ack / [N]o > ").strip().lower()
        if reply in ("y", "yes"):
            return plan
        if reply not in ("b", "back"):
            return None


def scroll_offset(index, top, height, total):
    top = min(top, max(0, total - height))
    if index < top:
        return index
    if index >= top + height:
        return index - height + 1
    return top


class Menu(Screen):
    def __init__(self, window, rows, names, target, ready, profile="Custom", *, sizes=None):
        super().__init__(window, palette())
        self.rows = rows
        self.names = names
        self.target = target
        self.ready = ready
        self.ghost_position = None
        self.profiles = profiles(names)
        self.selected = self.profiles[profile].copy()
        self.profile_index = None
        self.link_index = None
        self.query = ""
        self.searching = False
        self.selected_only = False
        self.collapsed = set()
        self.help_open = False
        self.visible = names
        if sizes is None:
            sizes = software.apt_sizes(software.plan_jobs(names, ready)) if ready is not None else {}
        self.sizes = sizes
        self.files = {name: [] for name in names}
        for name, _, relative in rows:
            if name in self.files:
                self.files[name].append(relative)
        self.kept = {rel for paths in self.files.values() for rel in paths
                     if (target / rel).exists() or (target / rel).is_symlink()}
        self.jobs = {name: software.plan_jobs({name}, ready) if ready is not None else []
                     for name in names}
        self.states = {name: self.module_state(name) for name in names}
        self.estimates = {name: estimate(self.jobs[name], {name} & EXTENSIONS.keys(), ready, sizes)
                          for name in names}
        self.cursor = 0
        self.top = 0
        self.review = None
        self.review_top = 0
        self.message = ""

    def module_state(self, name):
        if self.ready is not None:
            requirements = software.REQUIREMENTS.get(name, (name,))
            if requirements:
                if not self.jobs[name] and (name not in EXTENSIONS or name in self.ready):
                    return "Ready"
                return "Mixed" if self.ready.intersection(requirements) else "New"
        files = self.files[name]
        present = self.kept.intersection(files)
        if not present:
            return "New"
        return "Ready" if len(present) == len(files) else "Mixed"

    def header(self):
        self.put(1, 2, "◆ dotfiles", "mint", True)
        self.put(1, 15, "Ubuntu", "muted")
        title = "Choose modules" if self.review is None else "Review setup"
        if self.help_open:
            title = "Keyboard help"
        elif self.profile_index is not None:
            title = "Installation profiles"
        elif self.link_index is not None:
            title = "Project links"
        self.put(1, self.width - len(title) - 2, title, "violet", True)
        for index, role in enumerate(["mint", "violet", "gold"]):
            start = 2 + (self.width - 4) * index // 3
            end = 2 + (self.width - 4) * (index + 1) // 3
            self.put(2, start, "━" * (end - start), role)

    def shortcuts(self, actions):
        x = 2
        used = sum(len(key) + len(label) + 1 for key, label in actions)
        gap = min(3, max(1, (self.width - used - 4) // max(1, len(actions) - 1)))
        for key, label in actions:
            self.put(self.height - 2, x, key, "mint", True)
            self.put(self.height - 2, x + len(key) + 1, label)
            x += len(key) + len(label) + 1 + gap

    def link_menu(self):
        active = self.visible[self.cursor]
        links = LINKS[active]
        self.put(3, 2, MODULES[active][0], "mint", True)
        column = max(len(label) for label, _ in links) + 6
        for i, (label, url) in enumerate(links):
            focused = i == self.link_index
            row = f"{'›' if focused else ' '} {label}"
            self.put(5 + i, 2, row.ljust(column - 3), "focus" if focused else "text")
            self.put(5 + i, column, url, "mint" if focused else "muted")
        url = links[self.link_index][1]
        if column + len(url) >= self.width:
            for i, line in enumerate(textwrap.wrap(url, self.width - 5, break_on_hyphens=False)):
                self.put(self.height - 5 + i, 2, line, "mint")
        if self.message:
            self.put(self.height - 3, 2, self.message, "gold")
        self.shortcuts([("↑↓", "Move"), ("Enter", "Open in browser"), ("Esc", "Back")])

    def select_link(self, key, direction):
        links = LINKS[self.visible[self.cursor]]
        self.message = ""
        if key in ("\x1b", "r", "R"):
            self.link_index = None
        elif key in ENTER:
            try:
                opened = webbrowser.open_new_tab(links[self.link_index][1])
            except (OSError, webbrowser.Error):
                opened = False
            if not opened:
                self.message = "Could not open a browser. Copy the URL above."
        else:
            self.link_index = min(len(links) - 1, max(0, self.link_index + direction))

    def profile_menu(self):
        self.put(3, 2, "Choose a profile to replace the current selection.", "muted")
        for index, (name, keys) in enumerate(self.profiles.items()):
            focused = index == self.profile_index
            label = f"{'›' if focused else ' '} {name:11} {len(keys):2} items"
            self.put(5 + index, 2, label, "focus" if focused else "text", focused)
        name = list(self.profiles)[self.profile_index]
        keys = self.profiles[name]
        jobs = software.plan_jobs(keys, self.ready) if self.ready is not None else []
        size = estimate(jobs, keys.intersection(EXTENSIONS), self.ready, self.sizes)
        self.put(5, 28, f"{name} · {size}", "mint", True)
        if name == "Custom":
            description = "Restore your manual selection." if keys else "Start with an empty selection."
        elif name == "Full":
            description = "Select every available item, including optional helpers and services."
        else:
            description = ", ".join(MODULES[key][0] for key in self.names if key in keys)
        for i, line in enumerate(textwrap.wrap(description, self.width - 30)):
            self.put(7 + i, 28, line)
        self.put(self.height - 4, 2, "Custom remembers your last manual selection.", "gold")
        self.shortcuts([("↑↓", "Move"), ("Enter", "Use profile"), ("Esc", "Back")])

    def active(self):
        return self.visible[self.cursor] if self.visible else None

    def filter(self, query, *, focus=None):
        previous = focus or self.active()
        self.query = query
        names = [key for key in self.names if not self.selected_only or key in self.selected]
        self.visible = []
        for key in matches(names, query):
            heading = GROUP_OF[key]
            if heading in self.collapsed and not query and not self.selected_only:
                if heading not in self.visible:
                    self.visible.append(heading)
            else:
                self.visible.append(key)
        match = query.strip().casefold()
        if match in self.visible:
            self.cursor = self.visible.index(match)
        elif previous in self.visible:
            self.cursor = self.visible.index(previous)
        elif query:
            self.cursor = 0
        else:
            self.cursor = max(0, min(self.cursor, len(self.visible) - 1))
        self.top = 0

    def edit_search(self, key):
        if key == "\x1b":
            self.filter("")
            self.searching = False
        elif key in ENTER or key in (curses.KEY_UP, curses.KEY_DOWN):
            self.searching = False
            if self.visible and key not in ENTER:
                self.move(1 if key == curses.KEY_DOWN else -1)
        elif key in ("\b", "\x7f", curses.KEY_BACKSPACE):
            self.filter(self.query[:-1])
        elif isinstance(key, str) and key.isprintable():
            self.filter(self.query + key)

    def help(self):
        rows = [
            ("↑ ↓  J K", "Move · PgUp/PgDn scroll · Home/End jump"),
            ("← →", "Fold or expand the current category"),
            ("Space  A", "Toggle one / all visible items"),
            ("P", "Choose a profile or return to Custom"),
            ("/", "Search tools, descriptions and commands"),
            ("S", "Show selected items only / show all"),
            ("R", "Project links · Enter opens the selected URL"),
            ("Enter  Y", "Review the plan / apply from review"),
            ("Esc  Q", "Go back or clear a filter / quit"),
            ("Ready", "All requirements present"),
            ("Mixed", "Some requirements present"),
            ("New", "All requirements missing"),
        ]
        for i, (key, label) in enumerate(rows):
            self.put(4 + i, 3, key, "mint" if i < 9 else "gold", True)
            self.put(4 + i, 17, label)
        self.shortcuts([("?", "Close help"), ("Esc", "Back")])

    def footer(self):
        if self.searching:
            count = len(self.visible)
            suffix = "match" if count == 1 else "matches"
            self.put(self.height - 3, 2, f"/ {self.query}▏  {count} {suffix}", "gold")
            self.shortcuts([("Enter", "Browse results"), ("Esc", "Clear")])
            return
        if self.query:
            scope = "selected" if self.selected_only else "all"
            status = f"/ {self.query}   {len(self.visible)} results in {scope}   Esc clears search"
        elif self.selected_only:
            status = "Selected only   S shows all choices"
        else:
            status = "← → Fold / expand    + new file    = keep existing"
        self.put(self.height - 3, 2, self.message or status, "gold" if self.message else "muted")
        actions = [("P", "Profile"), ("/", "Search"), ("S", "All" if self.selected_only else "Selected"),
                   ("Space", "Toggle"), ("Enter", "Review"), ("?", "Help")]
        if self.width >= 78:
            actions.append(("Q", "Quit"))
        if self.width >= 90:
            actions.insert(4, ("A", "Shown"))
        self.shortcuts(actions)

    def choose(self):
        divider = min(53, self.width // 2 - 3)
        height = self.height - 8
        profile = next((name for name, keys in self.profiles.items()
                        if name != "Custom" and keys == self.selected), "Custom")
        self.put(3, 2, f"{profile} · {len(self.selected)}/{len(self.names)} selected", "mint", True)
        jobs = software.plan_jobs(self.selected, self.ready) if self.ready is not None else []
        extensions = self.selected.intersection(EXTENSIONS)
        size = estimate(jobs, extensions, self.ready, self.sizes)
        mode = "Configurations only" if self.ready is None else f"Download {size}"
        self.put(3, divider + 3, mode, "muted")
        active = self.active()
        if active is None:
            message = "No matches. Esc clears search." if self.query else "No selections yet. Press S to show all choices."
            self.put(6, 3, message, "gold")
            self.footer()
            return

        items = []
        for heading, group in GROUPS.items():
            members = [name for name in group if name in self.visible]
            if not members and heading not in self.visible:
                continue
            if items and height >= 22:
                items.append("")
            items.extend([heading, *members])
        index = items.index(active)
        self.top = scroll_offset(index, self.top, height, len(items))
        if index == self.top and index and items[index - 1] in GROUPS:
            self.top -= 1
        for offset, item in enumerate(items[self.top:self.top + height]):
            if item:
                self.draw_row(5 + offset, item, divider, item == active)
        for y in range(5, self.height - 3):
            self.put(y, divider, "│", "muted")
        if active in GROUPS:
            self.put(5, divider + 3, active, "mint", True)
            self.put(7, divider + 3, "Press → to expand.", "muted")
        else:
            self.details(active, divider + 3, len(jobs), len(extensions))
        self.footer()

    def draw_row(self, y, item, divider, focused):
        width = divider - 3
        if item in GROUPS:
            folded = item in self.visible
            count = len(self.selected.intersection(GROUPS[item]))
            heading = ("▸ " if folded else "▾ ") + item.upper()
            if folded and count:
                heading += f" ({count})"
            self.put(y, 2, heading[:width].ljust(width), "focus" if focused else "violet", True)
            return
        checked = item in self.selected
        prefix = ("› " if focused else "  ") + ("[✓] " if checked else "[ ] ")
        state = self.states[item]
        size = ""
        if width >= 40 and self.ready is not None:
            amount = self.estimates[item]
            if "unknown" in amount:
                amount = amount.split(" + ")[0] + "+" if " + " in amount else "?"
            size = f"{amount:>11}"
        status = f"{state:>5}"
        available = width - len(prefix + status + size) - 1
        label = MODULES[item][0]
        if len(label) > available:
            label = label[:available - 1] + "…"
        row = prefix + label.ljust(available + 1)
        role = "focus" if focused else ("mint" if checked else "text")
        self.put(y, 2, row, role, focused)
        color = {"Ready": "mint", "Mixed": "gold", "New": "muted"}[state]
        self.put(y, 2 + len(row), status, "focus" if focused else color)
        if size:
            self.put(y, divider - 1 - len(size), size, "focus" if focused else "muted")

    def details(self, active, x, install_count, extension_count):
        title, description = MODULES[active]
        self.put(5, x, title, "mint", True)
        files = self.files[active]
        jobs = self.jobs[active]
        details = []
        if self.ready is not None:
            if active in EXTENSIONS:
                action = "Enable" if active in self.ready else "Install and enable"
                details.append((action + " · merge missing settings", "mint"))
            if jobs:
                labels = [software.FONTS.get(job, job) for job in jobs]
                for line in textwrap.wrap("Install  " + ", ".join(labels), self.width - x - 2):
                    details.append((line, "mint"))
        selected = "Selected" if active in self.selected else "Unselected"
        state = self.states[active]
        state_label = f"{selected} · {state}"
        if self.ready is not None:
            size = self.estimates[active]
            if len(state_label) + len(size) + 3 > self.width - x - 9:
                state_label = selected
            state_label += " · " + size
        self.put(6, x, state_label, "gold" if active in self.selected else "muted")
        lines = textwrap.wrap(description, self.width - x - 2)
        for i, line in enumerate(lines):
            self.put(8 + i, x, line)
        y = 9 + len(lines)
        links = LINKS.get(active, [])
        if links:
            suffix = f"  +{len(links) - 1}" if len(links) > 1 else ""
            label = links[0][1] + suffix
            if len(label) > self.width - x - 6:
                label = f"Project links ({len(links)})"
            self.put(y, x, "R", "mint", True)
            self.put(y, x + 3, label, "violet")
            y += 2
        for rel in files:
            details.append(("= " + rel, "muted") if rel in self.kept else ("+ " + rel, "mint"))
        if details and y < self.height - 4:
            self.put(y, x, "SETUP", "gold", True)
            space = max(0, self.height - 4 - y)
            for i, (line, color) in enumerate(details[:space]):
                if i == space - 1 and len(details) > space:
                    self.put(y + i + 1, x, f"+ {len(details) - i} more in review", "muted")
                    break
                self.put(y + i + 1, x, line, color)
        show_selection = self.selected and y + len(details) < self.height - 7
        top = y + len(details) + 1
        bottom = self.height - (7 if show_selection else 4)
        width = self.width - x - 2
        if bottom - top >= 10 and width >= 42:
            left = x + (width - 42) // 2
            center = (top + bottom) // 2
            self.art.draw(self.window, active, center - 4, left)
            self.ghost_position = (center - 5, left + 20)
        elif bottom - top >= 8:
            self.art.draw_in_pane(self.window, active, top, bottom, x, self.width - 3)
        elif max(len(title), len(state_label)) < self.width - x - 8:
            self.art.draw(self.window, active, 4, self.width - 8, compact=True)
        if show_selection:
            paths = [rel for key in self.selected for rel in self.files[key]]
            kept_count = len(self.kept.intersection(paths))
            self.put(self.height - 6, x, "SELECTION", "violet", True)
            self.put(self.height - 5, x, f"{install_count} installs   {len(paths) - kept_count} new   {kept_count} kept")
            if extension_count:
                self.put(self.height - 4, x, f"{extension_count} GNOME extensions", "muted")

    def preview(self):
        self.put(3, 2, summary(self.review), "mint", True)
        size = estimate(self.review.jobs, self.review.extensions, self.ready, self.sizes)
        self.put(4, 2, f"Download {size} · direct downloads only", "gold")
        self.put(5, 2, f"Destination  {self.target}", "muted")
        lines = []
        for label, item in review_rows(self.review, self.target, self.sizes):
            for i, part in enumerate(textwrap.wrap(item, self.width - 14, break_on_hyphens=False)):
                lines.append((label if i == 0 else "", part, label == "Keep"))
        height = self.height - 11
        self.review_top = min(max(0, self.review_top), max(0, len(lines) - height))
        for i, (label, path, keep) in enumerate(lines[self.review_top:self.review_top + height]):
            self.put(7 + i, 2, label, "gold" if label in ("Install", "GNOME") else ("muted" if keep else "mint"))
            self.put(7 + i, 11, path, "muted" if keep else "text")
        if len(lines) > height:
            self.put(self.height - 4, 2, f"Lines {self.review_top + 1}–{self.review_top + height} of {len(lines)}   ↑↓ Scroll", "muted")
        if self.review.actionable:
            note = "Install first, then copy missing files. APT may ask for sudo." if self.review.jobs else "Apply the changes shown above?"
            self.put(self.height - 3, 2, note, "gold", True)
            self.shortcuts([("Y", "Apply setup"), ("Esc", "Back"), ("Q", "Cancel")])
        else:
            self.put(self.height - 3, 2, "Everything selected is already present.", "gold", True)
            self.shortcuts([("Esc", "Back"), ("Q", "Close")])

    def move(self, direction):
        self.cursor = min(len(self.visible) - 1, max(0, self.cursor + direction))

    def fold(self, close):
        active = self.active()
        if self.query or self.selected_only:
            self.message = "Clear filters to fold categories."
            return
        if close and active in MODULES:
            heading = GROUP_OF[active]
            self.collapsed.add(heading)
            self.filter("", focus=heading)
        elif not close and active in GROUPS:
            self.collapsed.discard(active)
            first = next(key for key in GROUPS[active] if key in self.names)
            self.filter("", focus=first)

    def toggle(self, keys):
        if self.selected.issuperset(keys):
            self.selected.difference_update(keys)
        else:
            self.selected.update(keys)
        self.profiles["Custom"] = self.selected.copy()
        if self.selected_only:
            self.filter(self.query)

    def browse(self, key, direction):
        self.message = ""
        active = self.active()
        if key == "\x1b":
            if self.query:
                self.filter("")
            elif self.selected_only:
                self.selected_only = False
                self.filter("")
            else:
                return False
        elif key == "/":
            self.searching = True
        elif key in ("s", "S"):
            self.selected_only = not self.selected_only
            self.filter(self.query)
        elif key in ("p", "P"):
            self.profile_index = next((i for i, keys in enumerate(self.profiles.values())
                                       if self.selected == keys), 0)
        elif key in ENTER:
            if self.selected:
                self.review = software.make_plan(self.rows, self.selected, self.target, self.ready)
                self.review_top = 0
            else:
                self.message = "Press Space to select a module first."
        elif active:
            if key in ("r", "R") and active in LINKS:
                self.link_index = 0
            elif direction:
                self.move(direction)
            elif key in (curses.KEY_LEFT, curses.KEY_RIGHT):
                self.fold(key == curses.KEY_LEFT)
            elif key == " " and active in GROUPS:
                self.fold(False)
            elif key == " ":
                self.toggle({active})
            elif key in ("a", "A"):
                self.toggle(set(self.visible).intersection(MODULES))
        return True

    def select_profile(self, key, direction):
        if key == "\x1b":
            self.profile_index = None
        elif key in ENTER:
            self.selected = list(self.profiles.values())[self.profile_index].copy()
            self.profile_index = None
            self.selected_only = False
            self.collapsed.clear()
            self.filter("")
            self.cursor = self.top = 0
        else:
            self.profile_index = min(len(self.profiles) - 1, max(0, self.profile_index + direction))

    def draw(self):
        self.clear()
        self.ghost_position = None
        if self.width < 66 or self.height < 19:
            self.put(0, 0, "Resize to 66 × 19 or use --plain. Q quits.", "gold")
            self.window.refresh()
            return
        self.header()
        if self.help_open:
            self.help()
        elif self.link_index is not None:
            self.link_menu()
        elif self.profile_index is not None:
            self.profile_menu()
        elif self.review is not None:
            self.preview()
        else:
            self.choose()
        if not self.ghost_position:
            self.ghost_position = (0, self.width // 2 - 5)
        self.animate()

    def animate(self):
        if self.ghost_position:
            y, x = self.ghost_position
            self.ghost.draw(self.window, y, x, small=y == 0)
        self.window.refresh()

    def run(self):
        self.window.keypad(True)
        curses.set_escdelay(40)
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        self.window.timeout(165)
        self.draw()
        while True:
            try:
                key = self.window.get_wch()
            except curses.error:
                # Only repaint the sprite while idle, keeping file checks off the timer.
                self.animate()
                continue
            if key == curses.KEY_RESIZE:
                self.draw()
                continue
            if self.width < 66 or self.height < 19:
                if key in ("q", "Q"):
                    return None
                continue
            direction = {
                "k": -1, curses.KEY_UP: -1, "j": 1, curses.KEY_DOWN: 1,
                curses.KEY_NPAGE: self.height - 11, curses.KEY_PPAGE: 11 - self.height,
                curses.KEY_HOME: -10000, curses.KEY_END: 10000,
            }.get(key, 0)
            if self.searching:
                self.edit_search(key)
            elif key in ("q", "Q"):
                return None
            elif key == "?":
                self.help_open = not self.help_open
            elif self.help_open:
                if key in ("\x1b", *ENTER):
                    self.help_open = False
            elif self.link_index is not None:
                self.select_link(key, direction)
            elif self.profile_index is not None:
                self.select_profile(key, direction)
            elif self.review is not None:
                if key in ("y", "Y") and self.review.actionable:
                    return self.review
                if key in ("\x1b", "b", "B", curses.KEY_BACKSPACE):
                    self.review = None
                self.review_top += direction
            elif not self.browse(key, direction):
                return None
            self.draw()


def main():
    parser = argparse.ArgumentParser(description="Review selected Ubuntu apps, fonts, GNOME extensions and settings before applying.")
    parser.add_argument("--target", type=Path, help="Alternate home directory (configuration files only)")
    parser.add_argument("--config-only", action="store_true", help="Skip software and GNOME changes")
    parser.add_argument("--list", action="store_true", help="List modules with descriptions and exit")
    parser.add_argument("--plain", action="store_true", help="Use a numbered text menu")
    parser.add_argument("--profile", type=str.title, choices=list(PROFILE_MODULES), default="Custom",
                        help="Start with a profile you can edit before review")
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
    size = shutil.get_terminal_size()
    use_plain = (args.plain or not sys.stdin.isatty() or not sys.stdout.isatty()
                 or os.getenv("TERM", "dumb") == "dumb" or size.columns < 66 or size.lines < 19
                 or sys.stdout.encoding.lower() != "utf-8")

    def scan():
        if config_only:
            return None, {}
        ready = software.detect()
        return ready, software.apt_sizes(software.plan_jobs(names, ready))

    def pick(window):
        ready, sizes = startup(window, scan, config_only)
        return Menu(window, rows, names, target, ready, args.profile, sizes=sizes).run()

    if use_plain:
        ready = None if config_only else software.detect()
        plan = plain_menu(names, rows, target, ready, args.profile)
    else:
        plan = curses.wrapper(pick)
    if plan is None:
        return
    progress = software.Progress.for_plan(plan, wait=None if use_plain else show_work)
    try:
        count = software.apply(plan, target, progress)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        reason = str(error)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            reason = error.stderr.decode(errors="replace") if isinstance(error.stderr, bytes) else error.stderr
        if not progress.failed:
            progress.failed.append(progress.current)
        if not use_plain:
            curses.wrapper(finish, progress, reason.strip() or "Installation failed")
        print(progress.summary(), file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr:
            print(reason.strip(), file=sys.stderr)
        raise
    if not use_plain:
        curses.wrapper(finish, progress)
    print(f"\nSetup complete. Copied {count} files and kept {len(plan.files) - count} existing paths.")
    print(progress.summary())


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        sys.exit("\nSetup cancelled.")
    except subprocess.CalledProcessError as error:
        sys.exit(f"Setup stopped at {error.cmd[0]} (exit {error.returncode}). Fix the error above and rerun.")
    except (OSError, ValueError, curses.error) as error:
        sys.exit(str(error))
