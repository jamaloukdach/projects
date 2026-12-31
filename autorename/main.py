#!/usr/bin/env python3
"""Suggest content-based filenames and apply them only when asked."""

from __future__ import annotations

import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path


def content_label(path: Path) -> str:
    with path.open("rb") as file:
        head = file.read(8192)
    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith((b"\x89PNG", b"\xff\xd8\xff", b"GIF8")):
        return "image"
    if head.startswith((b"PK\x03\x04", b"Rar!\x1a\x07", b"7z\xbc\xaf")):
        return "archive"
    if b"\x00" in head:
        return "binary"
    try:
        text = head.decode("utf-8-sig", errors="ignore")
    except UnicodeDecodeError:
        return "file"
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    first = re.sub(r"^#+\s*", "", first)
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", first).strip("-").lower()[:48]
    return slug or "text"


def free_name(parent: Path, name: str) -> Path:
    candidate = parent / name
    counter = 1
    while candidate.exists():
        candidate = parent / f"{Path(name).stem}-{counter}{Path(name).suffix}"
        counter += 1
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

    plan: list[tuple[Path, Path]] = []
    for path in root.iterdir():
        if path.is_symlink() or not path.is_file():
            continue
        try:
            label = content_label(path)
            stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y%m%d")
            new_name = f"{stamp}-{label}{path.suffix.lower()}"
            if new_name.casefold() != path.name.casefold():
                plan.append((path, free_name(root, new_name)))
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
            old.rename(free_name(root, new.name))
            renamed += 1
        except OSError as error:
            print(f"Could not rename {old}: {error}")
    print(f"Renamed {renamed} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
