#!/usr/bin/env python3
"""Capture, search, classify, and clean plain-text clipboard entries on Windows."""

from __future__ import annotations

import argparse
import re
import sqlite3
import time
from datetime import datetime
from pathlib import Path


EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
URL = re.compile(r"https?://\S+", re.IGNORECASE)
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d ()-]{7,}\d)(?!\w)")
SECRET = re.compile(r"\b(password|passwd|api[_ -]?key|secret|access[_ -]?token)\b", re.IGNORECASE)


def clipboard_text() -> str:
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    try:
        return root.clipboard_get()
    finally:
        root.destroy()


def classify(value: str) -> str:
    if EMAIL.search(value):
        return "email"
    if URL.search(value):
        return "url"
    if PHONE.search(value):
        return "phone"
    if value.strip().startswith(("{", "[")):
        return "data"
    return "text"


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS clips (id INTEGER PRIMARY KEY, captured TEXT, kind TEXT, body TEXT UNIQUE)")
    return db


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("read", "clean", "watch", "search"))
    parser.add_argument("--db", type=Path, default=Path.home() / ".clipboard-intelligence.sqlite3")
    parser.add_argument("--query", help="text to find in saved clips")
    parser.add_argument("--interval", type=float, default=1.0, help="watch polling interval in seconds")
    args = parser.parse_args()
    if args.interval <= 0:
        print("--interval must be greater than zero.")
        return 2

    if args.command in {"read", "clean"}:
        try:
            value = clipboard_text()
        except Exception as error:
            print(f"Could not read plain-text clipboard: {error}")
            return 2
        if args.command == "clean":
            value = "\n".join(line.rstrip() for line in value.replace("\r\n", "\n").replace("\r", "\n").split("\n")).strip()
        print(f"Type: {classify(value)}\n{value}")
        return 0

    db = connect(args.db.expanduser())
    try:
        if args.command == "search":
            if not args.query:
                print("Use --query with search.")
                return 2
            rows = db.execute("SELECT captured, kind, body FROM clips WHERE body LIKE ? ORDER BY id DESC LIMIT 30", (f"%{args.query}%",)).fetchall()
            for captured, kind, body in rows:
                print(f"[{captured}] {kind}: {body[:240].replace(chr(10), ' ')}")
            print(f"{len(rows)} result(s).")
            return 0

        print("Watching plain-text clipboard. Press Ctrl+C to stop.")
        previous = ""
        try:
            while True:
                try:
                    value = clipboard_text()
                    if value and value != previous:
                        previous = value
                        if SECRET.search(value):
                            print("Skipped a clip that looks like it may contain a secret.")
                        else:
                            captured = datetime.now().astimezone().isoformat(timespec="seconds")
                            db.execute("INSERT OR IGNORE INTO clips(captured, kind, body) VALUES (?, ?, ?)", (captured, classify(value), value))
                            db.commit()
                            print(f"Saved {classify(value)} clip ({len(value)} characters).")
                except Exception:
                    pass
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nStopped.")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
