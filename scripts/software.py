"""Plan and install only the dependencies of selected desktop modules."""
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
import os
import sys
import platform
import shutil
import subprocess
import tempfile

from scripts import install
from scripts.downloads import ASSETS, install_download
from scripts.gnome import EXTENSIONS, installed, install_extension


FONTS = {
    "font-geist-nf": "GeistMono Nerd Font",
    "font-geist": "Geist Mono",
    "font-maple": "Maple Mono NF",
    "font-plex": "IBM Plex Mono",
    "font-firacode": "FiraCode Nerd Font Mono",
    "font-ubuntu": "Ubuntu Sans Mono",
    "font-brahmi": "Noto Sans Brahmi",
    "font-hack": "Hack",
}
FONT_PACKAGES = {
    "font-plex": "fonts-ibm-plex", "font-ubuntu": "fonts-ubuntu",
    "font-brahmi": "fonts-noto-core", "font-hack": "fonts-hack",
}
SHELL_TOOLS = ("eza", "fzf", "zoxide")
REQUIREMENTS = {
    "ghostty": ("ghostty", "font-geist-nf"),
    "starship": ("starship", "font-geist-nf"),
    "shell": ("bash", "zsh", "git", *SHELL_TOOLS, "oh-my-zsh",
              "zsh-autosuggestions", "zsh-syntax-highlighting"),
    "tools": ("htop", "neofetch", "micro"),
    "cli-essentials": ("bat", "fd-find", "ripgrep", *SHELL_TOOLS),
    "vicinae": ("vicinae", "font-geist"),
    "gtk": (),
    "gestures": ("touchegg", "xbindkeys", "xdotool", "diodon"),
    "audio": ("wireplumber",),
    "cursor": ("cursor", "font-maple"),
    "vscode": ("vscode", "font-plex", "font-firacode"),
    "git": ("git", "gh", "meld"),
    "sourcegit": ("git", "sourcegit"),
    "zyntaxai": ("zyntaxai",),
    "asus": ("libnotify-bin",),
    "localsend": ("localsend", "python3-pil", "inotify-tools", "xclip", "libnotify-bin"),
    "macro-deck": ("macro-deck", "cursor", "zsh", "libnotify-bin"),
    "ollama": ("ollama",),
    "quickbuds": ("quickbuds", "bluez"),
    "uv": ("uv",),
    "rex": ("rex",),
    "lunel": ("lunel",),
}
# Extra install tools are only needed if the associated app is missing.
INSTALL_TOOLS = {"vicinae": ("jq",), "ollama": ("zstd",), "lunel": ("nodejs", "npm")}
CLI = {
    "vscode": "code", "zyntaxai": "zyntax", "macro-deck": "MacroDeck",
    "lunel": "lunel-cli", "nodejs": "node", "inotify-tools": "inotifywait",
    "libnotify-bin": "notify-send", "fontconfig": "fc-list", "dconf-cli": "dconf",
    "fd-find": "fd", "ripgrep": "rg",
}
ALTERNATE_COMMANDS = {"bat": ("batcat",), "fd-find": ("fdfind",)}
DEB_IDS = {
    "vscode": "code", "zyntaxai": "zyntax-ai", "localsend": "localsend",
    "macro-deck": "macro-deck", "sourcegit": "sourcegit", "cursor": "cursor", "ghostty": "ghostty",
}
ZSH_REPOS = {
    "oh-my-zsh": "ohmyzsh/ohmyzsh",
    "zsh-autosuggestions": "zsh-users/zsh-autosuggestions",
    "zsh-syntax-highlighting": "zsh-users/zsh-syntax-highlighting",
}


@dataclass
class Plan:
    files: list[install.FileAction]
    jobs: list[str]
    extensions: list[str]
    required_by: dict[str, list[str]] = field(default_factory=dict)
    present: set[str] = field(default_factory=set)

    @property
    def new_count(self):
        return sum(not action.keep for action in self.files)

    @property
    def actionable(self):
        return bool(self.jobs or self.extensions or self.new_count)


def zsh_path(key):
    root = Path.home() / ".oh-my-zsh"
    return root if key == "oh-my-zsh" else root / "custom/plugins" / key


def on_path(command):
    candidate = Path.home() / ".local/bin" / command
    return bool(shutil.which(command)) or (candidate.is_file() and os.access(candidate, os.X_OK))


def detect():
    """Use exact package, command and font family matches. Never launch an app to probe it."""
    ready = set()
    if shutil.which("dpkg-query"):
        packages = subprocess.check_output(
            ["dpkg-query", "-W", "-f=${binary:Package}\\t${db:Status-Status}\\n"], text=True)
        ready = {row.split("\t")[0].split(":")[0] for row in packages.splitlines()
                 if row.endswith("\tinstalled")}
    keys = {key for group in (*REQUIREMENTS.values(), *INSTALL_TOOLS.values()) for key in group}
    for key in keys | {"curl", "fontconfig", "dconf-cli"}:
        if key in ZSH_REPOS or key in FONTS or key in ("python3-pil", "rex"):
            continue
        commands = (CLI.get(key, key), *ALTERNATE_COMMANDS.get(key, ()))
        if DEB_IDS.get(key) in ready or any(on_path(command) for command in commands):
            ready.add(key)
    for key in ZSH_REPOS:
        marker = "oh-my-zsh.sh" if key == "oh-my-zsh" else key + ".plugin.zsh"
        if (zsh_path(key) / marker).is_file():
            ready.add(key)
        else:
            ready.discard(key)
    # Ubuntu's unrelated Perl automation package also has an executable named rex.
    ready.discard("rex")
    if any(os.access(directory / "rex", os.X_OK) for directory in
           (Path.home() / ".local/bin", Path("/usr/local/bin"))):
        ready.add("rex")
    elif Path("/usr/bin/rex").is_file() and shutil.which("dpkg-query"):
        maintainer = subprocess.run(["dpkg-query", "-W", "-f=${Maintainer}", "rex"],
                                    capture_output=True, text=True)
        if "superlogical" in maintainer.stdout.lower():
            ready.add("rex")
    for folder in [Path.home() / "Applications", Path.home() / "AppImages"]:
        if folder.is_dir():
            for file in folder.iterdir():
                if file.suffix.lower() != ".appimage" or not file.is_file() or not os.access(file, os.X_OK):
                    continue
                for key in ("quickbuds", "sourcegit", "localsend", "cursor", "vicinae", "zyntaxai"):
                    if file.stem.lower().startswith(key):
                        ready.add(key)
    ready.update(key for key, (_, uuid, _) in EXTENSIONS.items() if installed(uuid))
    if shutil.which("fc-list"):
        fonts = subprocess.check_output(["fc-list", "--format=%{family}\\n"], text=True)
        families = {part.strip().casefold() for line in fonts.splitlines() for part in line.split(",")}
        ready.update(key for key, name in FONTS.items() if name.casefold() in families)
    return ready


def plan_jobs(selected, ready):
    jobs = []

    def require(key):
        if key in ready or key in jobs:
            return
        if key in ASSETS:
            require("curl")
        if key in FONTS:
            require("fontconfig")
        for tool in INSTALL_TOOLS.get(key, ()):
            require(tool)
        jobs.append(key)

    for module in REQUIREMENTS:
        if module in selected:
            for key in REQUIREMENTS[module]:
                require(key)
    for font in FONTS:
        if font in selected:
            require(font)
    for key in EXTENSIONS:
        if key in selected:
            require("dconf-cli")
            if key not in ready:
                require("curl")
    return jobs


def make_plan(rows, selected, target, ready):
    files = install.plan_restore(rows, selected, target)
    if ready is None:
        return Plan(files, [], [])
    plan = Plan(files, plan_jobs(selected, ready), [k for k in EXTENSIONS if k in selected])
    for module in sorted(selected):
        for job in plan_jobs({module}, ready):
            plan.required_by.setdefault(job, []).append(module)
        plan.present.update(ready.intersection(REQUIREMENTS.get(module, (module,))))
    return plan


def apt_name(key):
    if key in ASSETS or key in ZSH_REPOS or key == "lunel":
        return None
    return FONT_PACKAGES.get(key, key)


def apt_sizes(jobs):
    """Read direct package sizes in one offline query. An incomplete cache is fine."""
    packages = [apt_name(key) for key in jobs if apt_name(key)]
    if not packages:
        return {}
    try:
        result = subprocess.run(
            ["apt-cache", "--no-all-versions", "show", *packages],
            text=True, capture_output=True, timeout=3,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {}
    sizes = {}
    package = None
    for line in result.stdout.splitlines():
        if line.startswith("Package: "):
            package = line[9:]
        elif package and line.startswith("Size: ") and line[6:].isdigit():
            sizes[package] = int(line[6:])
        elif not line:
            package = None
    return sizes


def download_size(jobs, missing_extensions, sizes):
    """Return known direct download bytes and the number of unpriced sources."""
    keys = set(jobs).union(missing_extensions)
    keys.update(key + "-installer" for key in keys.intersection({"vicinae", "quickbuds"}))
    total = unknown = 0
    for key in keys:
        size = ASSETS[key].get("bytes") if key in ASSETS else sizes.get(apt_name(key))
        if size is None:
            unknown += 1
        else:
            total += size
    return total, unknown


def describe(key):
    if key in EXTENSIONS:
        title, uuid, _ = EXTENSIONS[key]
        action = "enable" if installed(uuid) else "install and enable"
        return f"{title} · {action} and merge missing settings"
    label = FONTS.get(key, key)
    if apt_name(key):
        return f"{label} · APT" if key not in FONTS else f"{label} · APT ({apt_name(key)})"
    if key in ZSH_REPOS:
        return f"{key} · GitHub"
    if key == "lunel":
        return "Lunel CLI · npm (user install)"
    if key == "ghostty":
        return "Ghostty · community Ubuntu 24.04 package"
    if key == "ollama":
        return "Ollama · Linux runtime"
    if key in DEB_IDS:
        return f"{label} · verified Debian package"
    return f"{label} · verified user download"


def apt_install(packages):
    prefix = [] if os.geteuid() == 0 else ["sudo"]
    subprocess.run([*prefix, "apt-get", "install", "--no-remove", "-y", *packages], check=True)


@dataclass
class Progress:
    total: int
    completed: int = 0
    installed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    copied: list[str] = field(default_factory=list)
    extensions: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    current: str = "Checking requirements"
    wait: Callable | None = None

    @classmethod
    def for_plan(cls, plan, wait=None):
        total = len(plan.jobs) + bool(plan.jobs) + len(plan.extensions) + len(plan.files)
        return cls(total, skipped=sorted(plan.present.difference(plan.extensions)), wait=wait)

    def summary(self):
        return (f"Installed {len(self.installed)}   ·   Skipped {len(self.skipped)}"
                f"   ·   Failed {len(self.failed)}")

    def results(self):
        for label, items in (("Failed", self.failed), ("Installed", self.installed),
                             ("GNOME", self.extensions), ("Copied", self.copied), ("Skipped", self.skipped)):
            for item in items:
                yield label, FONTS.get(item, item)

    def check(self, label):
        self.current = label
        return self.wait(self, detect) if self.wait else detect()

    def advance(self, label, count=1):
        self.completed += count
        filled = 16 * self.completed // self.total
        percent = 100 * self.completed // self.total
        bar = "#" * filled + "-" * (16 - filled)
        if self.wait and sys.stdout.isatty() and not os.getenv("NO_COLOR"):
            bar = "\033[96m" + "█" * filled + "\033[90m" + "░" * (16 - filled) + "\033[0m"
        print(f"[{bar}] {percent:3}%  {self.completed}/{self.total}  {label}", flush=True)


def install_jobs(jobs, progress=None):
    if not jobs:
        return
    if progress is None:
        progress = Progress(len(jobs) + 1)
    ready = progress.check("Checking installed tools")
    missing = [key for key in jobs if key not in ready]
    if len(missing) < len(jobs):
        skipped = len(jobs) - len(missing)
        progress.skipped.extend(key for key in jobs if key in ready)
        progress.advance("Already installed", skipped)
    if not missing:
        return
    if platform.machine() != "x86_64" and any(k in ASSETS and k not in FONTS for k in missing):
        raise ValueError("These Linux release packages require x86-64. Use --config-only for other hardware.")
    if "ghostty" in missing:
        os_release = platform.freedesktop_os_release()
        if os_release.get("ID") != "ubuntu" or os_release.get("VERSION_ID") != "24.04":
            raise ValueError("The Ghostty package targets Ubuntu 24.04. Install Ghostty for this OS first.")
    apt_packages = [apt_name(k) for k in missing if apt_name(k)]
    if apt_packages:
        progress.current = "APT · " + ", ".join(apt_packages)
        print("Installing with " + progress.current, flush=True)
        apt_install(apt_packages)
        progress.installed.extend(k for k in missing if apt_name(k))
        progress.advance("APT packages installed", len(apt_packages))
    prefix = Path.home() / ".local"
    for key in missing:
        if apt_name(key):
            continue
        progress.current = f"Installing {describe(key)}"
        print(progress.current, flush=True)
        if key in ZSH_REPOS:
            dest = zsh_path(key)
            if dest.exists() or dest.is_symlink():
                raise ValueError(f"Check the existing incomplete installation at {dest}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "clone", "--depth", "1", f"https://github.com/{ZSH_REPOS[key]}.git", dest],
                           check=True)
        elif key == "lunel":
            subprocess.run(["npm", "install", "--global", "--prefix", prefix,
                            "--engine-strict", "--ignore-scripts", "lunel-cli@0.1.122"], check=True)
        else:
            (prefix / "bin").mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="dotfiles-") as tmp:
                install_download(key, Path(tmp), prefix, apt_install, progress=progress)
        progress.installed.append(key)
        progress.advance(f"Installed {FONTS.get(key, key)}")
    unverified = set(missing).difference(progress.check("Verifying software"))
    if unverified:
        progress.installed = [key for key in progress.installed if key not in unverified]
        progress.failed.extend(sorted(unverified))
        progress.current = "Verification · " + ", ".join(sorted(unverified))
        raise ValueError("Check these installations before retrying: " + ", ".join(sorted(unverified)))


def apply(plan, target, progress=None):
    if plan.extensions and not all(shutil.which(tool) for tool in ("gnome-extensions", "gnome-shell", "gsettings")):
        raise ValueError("Run GNOME extension setup from a GNOME desktop session.")
    # Verification is a separate step so a failed install never reaches 100%.
    progress = progress or Progress.for_plan(plan)
    if plan.jobs:
        install_jobs(plan.jobs, progress)
        progress.advance("Software verified")
    for extension in plan.extensions:
        title = EXTENSIONS[extension][0]
        progress.current = f"Setting up {title}"
        print(progress.current, flush=True)
        install_extension(extension, progress=progress)
        progress.extensions.append(title)
        progress.advance(f"Processed {title}")

    def report(action, destination):
        path = str(destination.relative_to(target))
        if action == "copied":
            progress.copied.append(path)
        else:
            progress.skipped.append(path)
        progress.advance(f"{action.strip()}  {path}")

    progress.current = "Restoring settings"
    return install.restore(plan.files, target, apply=True, report=report)
