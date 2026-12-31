#!/usr/bin/env python3
"""Sort files by content signatures, with a preview before any move."""

from __future__ import annotations

import argparse
import json
import shutil
import zipfile
from pathlib import Path


SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "Images"),
    (b"\xff\xd8\xff", "Images"),
    (b"GIF87a", "Images"),
    (b"GIF89a", "Images"),
    (b"%PDF-", "Documents"),
    (b"\x1f\x8b", "Archives"),
    (b"Rar!\x1a\x07", "Archives"),
    (b"7z\xbc\xaf\x27\x1c", "Archives"),
)


def detect(path: Path) -> str:
    with path.open("rb") as file:
        head = file.read(8192)
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(path) as archive:
                names = set(archive.namelist())
            if "[Content_Types].xml" in names and any(
                name.startswith(("word/", "xl/", "ppt/")) for name in names
            ):
                return "Documents"
        except (OSError, zipfile.BadZipFile):
            pass
        return "Archives"
    for signature, category in SIGNATURES:
        if head.startswith(signature):
            return category
    if b"\x00" not in head:
        try:
            text = head.decode("utf-8-sig").lstrip()
            if text.startswith(("{", "[")):
                try:
                    json.loads(text)
                    return "Data"
                except json.JSONDecodeError:
                    pass
            if text.lower().startswith(("<!doctype html", "<html")):
                return "Web"
            if text.startswith(("#!", "import ", "from ", "def ", "class ")):
                return "Code"
            if text:
                return "Text"
        except UnicodeDecodeError:
            pass
    return "Other"


def unique_path(folder: Path, name: str) -> Path:
    target = folder / name
    index = 1
    while target.exists():
        target = folder / f"{Path(name).stem} ({index}){Path(name).suffix}"
        index += 1
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--apply", action="store_true", help="move files after preview")
    args = parser.parse_args()
    root = args.folder.expanduser()
    if not root.is_dir():
        print(f"Not a folder: {root}")
        return 2

    plan: list[tuple[Path, Path]] = []
    for item in root.iterdir():
        if item.is_symlink() or not item.is_file():
            continue
        try:
            category = detect(item)
            plan.append((item, unique_path(root / category, item.name)))
        except OSError as error:
            print(f"Skipped {item}: {error}")

    if not plan:
        print("No files found.")
        return 0
    for source, target in plan:
        print(f"{source.name} -> {target.parent.name}/{target.name}")
    if not args.apply:
        print("\nPreview only. Add --apply to move these files.")
        return 0

    moved = 0
    for source, planned in plan:
        try:
            planned.parent.mkdir(exist_ok=True)
            shutil.move(str(source), str(unique_path(planned.parent, source.name)))
            moved += 1
        except OSError as error:
            print(f"Could not move {source}: {error}")
    print(f"Moved {moved} file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
