"""Install the curated GNOME extensions and merge only their missing settings."""
import ast
import configparser
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

from scripts.downloads import download
from scripts.install import ROOT


EXTENSIONS = {
    "blur-my-shell": ("Blur My Shell", "blur-my-shell@aunetx", "Blur selected windows and desktop surfaces."),
    "openbar": ("Open Bar", "openbar@neuromorph", "Style the top bar, menus and dock."),
    "hidetopbar": ("Hide Top Bar", "hidetopbar@mathieu.bidon.ca", "Hide the top panel until the pointer reaches it."),
    "clipboard-indicator": ("Clipboard Indicator", "clipboard-indicator@tudmotu.com", "Browse recent clipboard entries from the top panel."),
}


def extension_settings(key):
    """Extract just this extension's dconf subtree, including nested groups."""
    prefix = "org/gnome/shell/extensions/" + key
    lines = []
    include = False
    for line in (ROOT / "desktop/gnome/desktop.dconf").read_text().splitlines():
        if line.startswith("["):
            section = line[1:-1]
            include = section == prefix or section.startswith(prefix + "/")
            if include:
                suffix = section[len(prefix):].lstrip("/") or "/"
                lines.append(f"[{suffix}]")
        elif include and line.strip():
            lines.append(line)
    return "\n".join(lines) + "\n"


def merge_settings(key):
    prefix = f"/org/gnome/shell/extensions/{key}/"
    current = configparser.ConfigParser(interpolation=None)
    current.read_string(subprocess.check_output(["dconf", "dump", prefix], text=True))
    desired = configparser.ConfigParser(interpolation=None)
    desired.read_string(extension_settings(key))
    lines = []
    for section in desired.sections():
        missing = [f"{name}={value}" for name, value in desired.items(section)
                   if not current.has_option(section, name)]
        if missing:
            lines.extend([f"[{section}]", *missing, ""])
    if lines:
        subprocess.run(["dconf", "load", prefix], input="\n".join(lines), text=True, check=True)


def installed(uuid):
    paths = [Path.home() / ".local/share", Path("/usr/share"), Path("/usr/local/share")]
    return any((folder / "gnome-shell/extensions" / uuid / "metadata.json").is_file()
               for folder in paths)


def queue_for_login(uuid):
    """Add this ID to the saved preferences if Shell has yet to discover it."""
    for name, enable in [("disabled-extensions", False), ("enabled-extensions", True)]:
        raw = subprocess.check_output(["gsettings", "get", "org.gnome.shell", name], text=True)
        values = ast.literal_eval(raw.strip().removeprefix("@as "))
        if (uuid in values) == enable:
            continue
        if enable:
            values.append(uuid)
        else:
            values.remove(uuid)
        subprocess.run(["gsettings", "set", "org.gnome.shell", name, repr(values)], check=True)


def install_extension(key, *, progress=None):
    title, uuid, _ = EXTENSIONS[key]
    if not installed(uuid):
        shell = subprocess.check_output(["gnome-shell", "--version"], text=True)
        major = re.search(r"\b(\d+)\.", shell)
        with tempfile.TemporaryDirectory() as tmp:
            archive = download(key, Path(tmp), progress)
            with zipfile.ZipFile(archive) as bundle:
                metadata = json.loads(bundle.read("metadata.json"))
            if metadata["uuid"] != uuid or not major or major[1] not in metadata["shell-version"]:
                raise ValueError(f"{title} bundle is incompatible with {shell.strip()}")
            subprocess.run(["gnome-extensions", "install", archive], check=True)
        if not installed(uuid):
            raise ValueError(f"Could not verify the installed extension {title}")
    merge_settings(key)
    enabled = subprocess.check_output(["gnome-extensions", "list", "--enabled"], text=True).splitlines()
    if uuid not in enabled:
        # Shell may discover newly unpacked extensions only at the next login.
        discovered = subprocess.check_output(["gnome-extensions", "list"], text=True).splitlines()
        if uuid not in discovered:
            queue_for_login(uuid)
            print(f"{title} is installed and queued for your next GNOME login.")
            return
        subprocess.run(["gnome-extensions", "enable", uuid], check=True)
        enabled = subprocess.check_output(["gnome-extensions", "list", "--enabled"], text=True).splitlines()
        if uuid not in enabled:
            raise ValueError(f"GNOME could not enable {title}. Check extension compatibility.")
    print(f"{title} enabled.")
