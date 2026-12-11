"""Use the package inventory as the source of the setup menu's upstream links."""
import re

from scripts.install import ROOT


FONT_PROJECTS = {
    "font-geist-nf": "Nerd Fonts",
    "font-firacode": "Nerd Fonts",
    "font-geist": "Geist",
    "font-maple": "Maple Mono",
    "font-plex": "IBM Plex",
    "font-ubuntu": "Ubuntu Font",
    "font-brahmi": "Noto Brahmi",
    "font-hack": "Hack",
}


def project_links(modules):
    try:
        inventory = (ROOT / "packages/README.md").read_text(encoding="utf-8")
    except OSError:
        return {}
    by_module = {}
    individual = {}
    for line in inventory.splitlines():
        if not line.startswith("| "):
            continue
        heading, _, sources = line[1:].partition("|")
        links = re.findall(r"\[([^\]]+)\]\((https://[^\s)]+)\)", sources)
        if heading.strip() in ("GNOME extensions", "Fonts"):
            individual.update(links)
        elif links:
            by_module[heading.strip()] = links

    result = {}
    for key, (title, _) in modules.items():
        project = FONT_PROJECTS.get(key, title)
        if project in individual:
            result[key] = [(project, individual[project])]
        elif title in by_module:
            result[key] = by_module[title]
    return result
