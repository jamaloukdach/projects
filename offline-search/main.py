#!/usr/bin/env python3
"""Index local text files and search them offline with SQLite FTS5."""

from __future__ import annotations

import argparse
import re
import sqlite3
from pathlib import Path


TEXT_TYPES = {".txt", ".md", ".rst", ".csv", ".json", ".html", ".htm", ".log", ".py", ".yaml", ".yml"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    index = commands.add_parser("index")
    index.add_argument("folder", type=Path)
    search = commands.add_parser("search")
    search.add_argument("query")
    parser.add_argument("--db", type=Path, default=Path.home() / ".offline-search.sqlite3")
    args = parser.parse_args()
    database = args.db.expanduser()
    database.parent.mkdir(parents=True, exist_ok=True)

    try:
        db = sqlite3.connect(database)
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS docs USING fts5(path UNINDEXED, content)")
    except sqlite3.Error as error:
        print(f"SQLite FTS5 is unavailable: {error}")
        return 2

    try:
        if args.command == "index":
            root = args.folder.expanduser()
            if not root.is_dir():
                print(f"Not a folder: {root}")
                return 2
            db.execute("DELETE FROM docs")
            count = 0
            for path in root.rglob("*"):
                if path.is_symlink() or not path.is_file() or path.suffix.lower() not in TEXT_TYPES:
                    continue
                try:
                    if path.stat().st_size > 2_000_000:
                        continue
                    content = path.read_text(encoding="utf-8", errors="replace")
                    db.execute("INSERT INTO docs(path, content) VALUES (?, ?)", (str(path.resolve()), content))
                    count += 1
                except OSError as error:
                    print(f"Skipped {path}: {error}")
            db.commit()
            print(f"Indexed {count} text file(s) into {database}")
            return 0

        terms = re.findall(r"[\w-]+", args.query, flags=re.UNICODE)
        if not terms:
            print("Enter at least one searchable word.")
            return 2
        expression = " AND ".join('"' + term.replace('"', '""') + '"' for term in terms)
        rows = db.execute(
            "SELECT path, snippet(docs, 1, '[', ']', ' … ', 18), bm25(docs) FROM docs WHERE docs MATCH ? ORDER BY bm25(docs) LIMIT 20",
            (expression,),
        ).fetchall()
        for path, excerpt, _score in rows:
            print(f"{path}\n  {excerpt}")
        print(f"{len(rows)} result(s).")
        return 0
    except sqlite3.Error as error:
        print(f"Search failed: {error}")
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
