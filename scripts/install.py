#!/usr/bin/env python3
"""Preview or restore selected files from this snapshot."""

import argparse
import csv
from dataclasses import dataclass
import json
from pathlib import Path
import stat
import sys


ROOT = Path(__file__).resolve().parent.parent


def read_manifest():
    with (ROOT / "install.tsv").open(newline="") as file:
        rows = list(csv.reader(file, delimiter="\t"))
    targets = set()
    for module, name, relative in rows:
        for path in (Path(name), Path(relative)):
            if path.is_absolute() or ".." in path.parts or not path.parts:
                raise ValueError(f"Invalid path in {module}: {path}")
        source = ROOT / name
        if not source.is_file() or not source.resolve().is_relative_to(ROOT):
            raise ValueError(f"Missing or external source: {source}")
        if relative in targets:
            raise ValueError(f"Conflicting target in manifest: {relative}")
        targets.add(relative)
    return rows


def render(source, target):
    text = source.read_text(encoding="utf-8")
    home = str(target)
    if source.suffix == ".json":
        home = json.dumps(home, ensure_ascii=False)[1:-1]
    return text.replace("@@HOME@@", home).encode("utf-8")


@dataclass(frozen=True)
class FileAction:
    module: str
    source: Path
    destination: Path
    keep: bool


def resolve_target(directory):
    target = directory.expanduser().resolve()
    if target == Path("/") or target.is_relative_to(ROOT):
        raise ValueError("Choose a home directory outside this repository")
    if "\n" in str(target) or "\r" in str(target):
        raise ValueError("Newlines in the target directory are unsupported")
    return target


def check_destination(dest, target):
    if not dest.parent.resolve().is_relative_to(target):
        raise ValueError(f"Destination points outside the target: {dest}")
    for parent in dest.parents:
        if parent.exists() or parent.is_symlink():
            if not parent.is_dir():
                raise ValueError(f"Expected a directory: {parent}")
            break


def plan_restore(rows, selected, target):
    actions = []
    for module, name, relative in rows:
        if module not in selected:
            continue
        dest = target / relative
        check_destination(dest, target)
        actions.append(FileAction(module, ROOT / name, dest, dest.is_symlink() or dest.exists()))
    return actions


def restore(actions, target, *, apply, report=print):
    copied = 0
    for action in actions:
        source, dest = action.source, action.destination
        if action.keep or dest.is_symlink() or dest.exists():
            report("skip  ", dest)
            continue
        if not apply:
            report("would copy", dest)
            continue
        check_destination(dest, target)
        data = render(source, target)
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            stream = dest.open("xb")
        except FileExistsError:
            report("skip  ", dest)
            continue
        try:
            with stream:
                stream.write(data)
            dest.chmod(0o755 if source.stat().st_mode & stat.S_IXUSR else 0o644)
        except (OSError, KeyboardInterrupt):
            dest.unlink(missing_ok=True)
            raise
        report("copied", dest)
        copied += 1
    return copied


def main():
    rows = read_manifest()
    modules = sorted({module for module, _, _ in rows})
    parser = argparse.ArgumentParser(
        description="Restore selected dotfiles. Default: preview only.",
        epilog="Modules: " + ", ".join(modules),
    )
    parser.add_argument("modules", nargs="*", help="One or more module names, or all")
    parser.add_argument("--target", type=Path, default=Path.home(), help="Destination home directory")
    parser.add_argument("--apply", action="store_true", help="Copy missing files, keeping existing paths")
    args = parser.parse_args()
    if not args.modules:
        parser.print_help()
        return
    unknown = set(args.modules) - set(modules) - {"all"}
    if unknown:
        parser.error("Unknown module: " + ", ".join(sorted(unknown)))
    try:
        target = resolve_target(args.target)
    except ValueError as error:
        parser.error(str(error))
    selected = set(modules if "all" in args.modules else args.modules)
    actions = plan_restore(rows, selected, target)
    restore(actions, target, apply=args.apply)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        sys.exit(str(error))
