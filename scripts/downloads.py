"""Verified release assets for the Ubuntu 24.04 x86-64 desktop."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
from urllib.parse import urlsplit
import zipfile

from scripts.install import ROOT


ASSETS = json.loads((ROOT / "packages/downloads.json").read_text())
BINARIES = {
    "starship": ("starship",), "uv": ("uv", "uvx"), "rex": ("rex",),
    "eza": ("eza",), "fzf": ("fzf",),
}
FONT_PATTERNS = {
    "font-geist": "geist-font/GeistMono/ttf/GeistMono-*.ttf",
    "font-geist-nf": "GeistMonoNerdFont-*.otf",
    "font-firacode": "FiraCodeNerdFontMono-*.ttf",
    "font-maple": "MapleMono-NF-*.ttf",
}


def fetch(url, destination, *, quiet=False):
    subprocess.run([
        "curl", "--fail", "--location", "--silent" if quiet else "--progress-bar", "--show-error",
        "--proto", "=https", "--proto-redir", "=https", "--retry", "2",
        "--connect-timeout", "20", "--output", destination, url,
    ], check=True, stderr=subprocess.PIPE if quiet else None)


def download(key, directory, progress=None):
    asset = ASSETS[key]
    destination = directory / Path(urlsplit(asset["url"]).path).name
    print(f"Downloading {key} from {urlsplit(asset['url']).hostname}", flush=True)
    if progress and progress.wait:
        progress.current = f"Downloading {key}"
        progress.wait(progress, lambda: fetch(asset["url"], destination, quiet=True),
                      destination, asset.get("bytes"))
        progress.current = f"Checking and installing {key}"
    else:
        fetch(asset["url"], destination)
    digest = hashlib.sha256()
    with destination.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    if digest.hexdigest() != asset["sha256"]:
        raise ValueError(f"{key}: checksum mismatch. Check the pinned release in packages/downloads.json.")
    return destination


def copy_new(stream, destination, mode):
    """Publish a complete file without replacing an existing file or symlink."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destination.parent) as pending:
        shutil.copyfileobj(stream, pending)
        pending.flush()
        os.fchmod(pending.fileno(), mode)
        os.link(pending.name, destination)


def install_fonts(key, archive, directory):
    directory.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        files = [name for name in bundle.namelist() if Path(name).match(FONT_PATTERNS[key])]
        if not files:
            raise ValueError(f"{key}: no matching font files")
        for name in files:
            dest = directory / Path(name).name
            if dest.exists() or dest.is_symlink():
                continue
            with bundle.open(name) as source:
                copy_new(source, dest, 0o644)
    subprocess.run(["fc-cache", "-f", directory], check=True)


def install_binaries(key, archive, directory):
    with tarfile.open(archive, "r:gz") as bundle:
        members = {Path(item.name).name: item for item in bundle if item.isfile()}
        for name in BINARIES[key]:
            if name not in members:
                raise ValueError(f"Missing executable in {key} archive: {name}")
        for name in reversed(BINARIES[key]):
            destination = directory / name
            if name == "uvx" and (destination.exists() or destination.is_symlink()):
                continue
            with bundle.extractfile(members[name]) as source:
                copy_new(source, destination, 0o755)


def install_ollama(archive, prefix):
    # Keep the binary and the matching GPU libraries together.
    directory = prefix / "opt" / ("ollama-" + ASSETS["ollama"]["sha256"][:12])
    directory.parent.mkdir(parents=True, exist_ok=True)
    if not directory.exists():
        with tempfile.TemporaryDirectory(dir=directory.parent) as tmp:
            extracted = Path(tmp) / "runtime"
            extracted.mkdir()
            subprocess.run(["tar", "--zstd", "-xf", archive, "--no-same-owner", "-C", extracted], check=True)
            if not (extracted / "bin/ollama").is_file():
                raise ValueError("Missing executable in Ollama archive")
            extracted.rename(directory)
    (prefix / "bin/ollama").symlink_to(directory / "bin/ollama")


def install_download(key, directory, prefix, apt_install, *, progress=None):
    archive = download(key, directory, progress)
    if key in FONT_PATTERNS:
        install_fonts(key, archive, prefix / "share/fonts/dotfiles" / key)
    elif key in BINARIES:
        install_binaries(key, archive, prefix / "bin")
    elif key == "ollama":
        install_ollama(archive, prefix)
    elif key in ("vicinae", "quickbuds"):
        installer = download(key + "-installer", directory, progress)
        if key == "vicinae":
            subprocess.run(["bash", installer, "--prefix", prefix, "--appimage", archive],
                           cwd=directory, check=True)
        else:
            subprocess.run(["sh", installer], env={**os.environ, "QB_APPIMAGE": str(archive)},
                           cwd=directory, check=True)
    else:
        if key == "zyntaxai":
            with zipfile.ZipFile(archive) as bundle:
                packages = [name for name in bundle.namelist() if name.endswith("_amd64.deb")]
                if len(packages) != 1:
                    raise ValueError("Expected one ZyntaxAI Debian package")
                archive = directory / "zyntaxai.deb"
                with bundle.open(packages[0]) as source:
                    copy_new(source, archive, 0o644)
        if archive.suffix != ".deb":
            raise ValueError(f"Unsupported package for {key}")
        apt_install([str(archive)])
