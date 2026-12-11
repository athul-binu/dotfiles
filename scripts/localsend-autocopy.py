#!/usr/bin/env python3
"""Watch LocalSend's shared_preferences.json and auto-copy newly received text and images to X11 clipboard."""

import io
import json
import subprocess
import sys
import time
from pathlib import Path
from PIL import Image, ImageOps

PREFS_DIR = Path.home() / ".local/share/localsend_app"
PREFS_FILE = PREFS_DIR / "shared_preferences.json"
STATE_FILE = Path.home() / ".local/state/localsend-autocopy-last-id"


def load_entries() -> list[dict]:
    """Read and parse flutter.ls_receive_history from LocalSend preferences."""
    if not PREFS_FILE.exists():
        return []
    for _ in range(5):
        try:
            data = json.loads(PREFS_FILE.read_text(encoding="utf-8"))
            raw_list = data.get("flutter.ls_receive_history", [])
            return [json.loads(item) for item in raw_list]
        except (json.JSONDecodeError, OSError):
            time.sleep(0.05)
    return []


def read_last_id() -> str | None:
    try:
        val = STATE_FILE.read_text(encoding="utf-8").strip()
        return val or None
    except OSError:
        return None


def write_last_id(entry_id: str) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(entry_id, encoding="utf-8")


def notify(summary: str, body: str) -> None:
    try:
        subprocess.run(
            ["notify-send", "-a", "LocalSend", summary, body],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        pass


def copy_text(text: str) -> bool:
    # Close stdout/stderr so xclip's background clipboard-owner child doesn't block subprocess.run
    proc = subprocess.run(
        ["xclip", "-selection", "clipboard"],
        input=text.encode("utf-8"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return proc.returncode == 0


def copy_image(path: Path) -> bool:
    for _ in range(20):
        if path.is_file() and path.stat().st_size > 0:
            break
        time.sleep(0.1)
    if not path.is_file():
        return False

    try:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img)
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            png_bytes = buf.getvalue()
    except Exception as exc:
        print(f"Failed to convert image {path}: {exc}", file=sys.stderr)
        return False

    proc = subprocess.run(
        ["xclip", "-selection", "clipboard", "-t", "image/png"],
        input=png_bytes,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return proc.returncode == 0


def handle_entry(entry: dict) -> None:
    if entry.get("isMessage"):
        text = entry.get("fileName") or ""
        if text and copy_text(text):
            preview = text.replace("\n", " ")[:60]
            notify("LocalSend Auto-Copy", f"Copied text: {preview}")
            print(f"Copied text message id={entry.get('id')}")
    elif entry.get("fileType") == "image" and entry.get("path"):
        img_path = Path(entry["path"])
        if copy_image(img_path):
            notify("LocalSend Auto-Copy", f"Copied image: {img_path.name}")
            print(f"Copied image {img_path} id={entry.get('id')}")


def main() -> None:
    PREFS_DIR.mkdir(parents=True, exist_ok=True)

    entries = load_entries()
    last_id = read_last_id()
    if last_id is None and entries:
        last_id = entries[0].get("id")
        if last_id:
            write_last_id(last_id)

    print(f"Watching {PREFS_FILE} (last_id={last_id})")

    watcher = subprocess.Popen(
        [
            "inotifywait",
            "-m",
            "-q",
            "-e",
            "close_write,moved_to,create",
            "--format",
            "%f",
            str(PREFS_DIR),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    assert watcher.stdout is not None
    try:
        for line in watcher.stdout:
            if line.strip() != PREFS_FILE.name:
                continue
            entries = load_entries()
            if not entries:
                continue
            newest_id = entries[0].get("id")
            if not newest_id or newest_id == last_id:
                continue

            new_entries = []
            for entry in entries:
                if entry.get("id") == last_id:
                    break
                new_entries.append(entry)
                if last_id is None:
                    break

            for entry in reversed(new_entries):
                handle_entry(entry)

            last_id = newest_id
            write_last_id(last_id)
    finally:
        watcher.terminate()
        watcher.wait()


if __name__ == "__main__":
    main()
