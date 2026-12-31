#!/usr/bin/env python3
"""Suggest content-based filenames and apply them only when asked."""

from __future__ import annotations

import argparse
import re
from datetime import datetime
from pathlib import Path


def content_info(path: Path) -> tuple[str, str]:
    with path.open("rb") as file:
        head = file.read(8192)
    if head.startswith(b"%PDF-"):
        return "pdf", ".pdf"
    if head.startswith(b"\x89PNG"):
        return "image", ".png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image", ".jpg"
    if head.startswith(b"GIF8"):
        return "image", ".gif"
    if head.startswith(b"PK\x03\x04"):
        return "archive", ".zip"
    if head.startswith(b"Rar!\x1a\x07"):
        return "archive", ".rar"
    if head.startswith(b"7z\xbc\xaf"):
        return "archive", ".7z"
    if b"\x00" in head:
        return "binary", ".bin"

    text = head.decode("utf-8-sig", errors="ignore")
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    is_markdown = first.startswith("#")
    first = re.sub(r"^#+\s*", "", first)
    if first.startswith(("{", "[")):
        label, extension = "data", ".json"
    elif first.lower().startswith(("<!doctype html", "<html")):
        label, extension = "web-page", ".html"
    elif first.startswith(("import ", "from ", "def ", "class ")):
        label, extension = "code", ".py"
    else:
        label, extension = re.sub(r"[^a-zA-Z0-9]+", "-", first).strip("-").lower()[:48] or "text", ".md" if is_markdown else ".txt"
    return label, extension


def available_name(parent: Path, name: str, reserved: set[str]) -> Path:
    candidate = parent / name
    counter = 1
    while candidate.name.casefold() in reserved or candidate.exists():
        candidate = parent / f"{Path(name).stem}-{counter}{Path(name).suffix}"
        counter += 1
    reserved.add(candidate.name.casefold())
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--apply", action="store_true", help="rename after preview")
    args = parser.parse_args()
    root = args.folder.expanduser()
    if not root.is_dir():
        print(f"Not a folder: {root}")
        return 2

    reserved = {path.name.casefold() for path in root.iterdir()}
    plan: list[tuple[Path, Path]] = []
    for path in root.iterdir():
        if path.is_symlink() or not path.is_file():
            continue
        try:
            label, extension = content_info(path)
            stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y%m%d")
            base_name = f"{stamp}-{label}{extension}"
            if base_name.casefold() != path.name.casefold():
                reserved.discard(path.name.casefold())
                target = available_name(root, base_name, reserved)
                plan.append((path, target))
        except OSError as error:
            print(f"Skipped {path}: {error}")

    if not plan:
        print("No rename suggestions.")
        return 0
    for old, new in plan:
        print(f"{old.name} -> {new.name}")
    if not args.apply:
        print("\nPreview only. Add --apply to rename these files.")
        return 0

    renamed = 0
    for old, new in plan:
        try:
            target = new if not new.exists() else available_name(root, new.name, reserved)
            old.rename(target)
            renamed += 1
        except OSError as error:
            print(f"Could not rename {old}: {error}")
    print(f"Renamed {renamed} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
