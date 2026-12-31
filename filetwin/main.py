#!/usr/bin/env python3
"""Find exact duplicate files, similar text, and visually similar images."""

from __future__ import annotations

import argparse
import hashlib
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path


TEXT_TYPES = {".txt", ".md", ".csv", ".log", ".json"}
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def image_hash(path: Path) -> int | None:
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        with Image.open(path) as image:
            pixels = list(image.convert("L").resize((8, 8)).getdata())
        average = sum(pixels) / len(pixels)
        result = 0
        for pixel in pixels:
            result = (result << 1) | int(pixel >= average)
        return result
    except Exception:
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--text-similarity", type=float, default=0.88)
    parser.add_argument("--image-distance", type=int, default=8)
    args = parser.parse_args()
    root = args.folder.expanduser()
    if not root.is_dir():
        print(f"Not a folder: {root}")
        return 2
    if not 0 < args.text_similarity <= 1 or args.image_distance < 0:
        print("Similarity must be in (0, 1]; image distance must be non-negative.")
        return 2

    paths = [path for path in root.rglob("*") if path.is_file() and not path.is_symlink()]
    exact: dict[tuple[int, str], list[Path]] = defaultdict(list)
    for path in paths:
        try:
            exact[(path.stat().st_size, digest(path))].append(path)
        except OSError as error:
            print(f"Skipped {path}: {error}")

    exact_paths = {path for group in exact.values() if len(group) > 1 for path in group}
    groups = [group for group in exact.values() if len(group) > 1]
    if groups:
        print("Exact duplicates:")
        for group in groups:
            print("  " + " == ".join(str(path.relative_to(root)) for path in group))

    docs: list[tuple[Path, str]] = []
    for path in paths:
        if path in exact_paths or path.suffix.lower() not in TEXT_TYPES:
            continue
        try:
            if path.stat().st_size <= 1_000_000:
                docs.append((path, path.read_text(encoding="utf-8", errors="ignore")))
        except OSError:
            pass
    similar_text = 0
    for index, (first, first_text) in enumerate(docs):
        for second, second_text in docs[index + 1:]:
            if max(len(first_text), len(second_text)) > max(1, min(len(first_text), len(second_text))) * 2:
                continue
            score = SequenceMatcher(None, first_text, second_text, autojunk=False).ratio()
            if score >= args.text_similarity:
                similar_text += 1
                print(f"Similar text ({score:.0%}): {first.relative_to(root)} <> {second.relative_to(root)}")

    images = [(path, image_hash(path)) for path in paths if path.suffix.lower() in IMAGE_TYPES]
    images = [(path, value) for path, value in images if value is not None and path not in exact_paths]
    similar_images = 0
    for index, (first, first_hash) in enumerate(images):
        for second, second_hash in images[index + 1:]:
            distance = bin(first_hash ^ second_hash).count("1")
            if distance <= args.image_distance:
                similar_images += 1
                print(f"Similar image (distance {distance}): {first.relative_to(root)} <> {second.relative_to(root)}")

    print(f"\n{len(groups)} exact group(s), {similar_text} similar text pair(s), {similar_images} similar image pair(s).")
    if not any(value is not None for _, value in images):
        print("Install Pillow to enable image similarity: python -m pip install Pillow")
    print("No files were changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
