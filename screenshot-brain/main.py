#!/usr/bin/env python3
"""OCR screenshots into a local searchable SQLite index."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".webp"}


def open_db(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS screenshots(path TEXT PRIMARY KEY, mtime REAL, text TEXT)")
    return db


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index")
    index.add_argument("folder", type=Path)
    search = commands.add_parser("search")
    search.add_argument("query")
    parser.add_argument("--db", type=Path, default=Path.home() / ".screenshot-brain.sqlite3")
    args = parser.parse_args()

    try:
        from PIL import Image
        import pytesseract
    except ImportError:
        print("Install OCR packages: py -m pip install Pillow pytesseract")
        return 2

    db = open_db(args.db.expanduser())
    try:
        if args.command == "index":
            root = args.folder.expanduser()
            if not root.is_dir():
                print(f"Not a folder: {root}")
                return 2
            indexed = 0
            for path in root.rglob("*"):
                if path.suffix.lower() not in IMAGE_TYPES or path.is_symlink():
                    continue
                try:
                    stamp = path.stat().st_mtime
                    prior = db.execute("SELECT mtime FROM screenshots WHERE path=?", (str(path.resolve()),)).fetchone()
                    if prior and prior[0] == stamp:
                        continue
                    with Image.open(path) as image:
                        text = pytesseract.image_to_string(image)
                    db.execute(
                        "INSERT OR REPLACE INTO screenshots(path, mtime, text) VALUES (?, ?, ?)",
                        (str(path.resolve()), stamp, text),
                    )
                    indexed += 1
                except Exception as error:
                    print(f"Skipped {path}: {error}")
            db.commit()
            print(f"Indexed {indexed} new or changed screenshot(s).")
            return 0

        rows = db.execute(
            "SELECT path, text FROM screenshots WHERE lower(text) LIKE lower(?) ORDER BY path LIMIT 100",
            (f"%{args.query}%",),
        ).fetchall()
        for path, text in rows:
            excerpt = next((line.strip() for line in text.splitlines() if args.query.casefold() in line.casefold()), "")
            print(f"{path}\n  {excerpt}")
        print(f"{len(rows)} match(es).")
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
