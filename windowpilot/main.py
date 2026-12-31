#!/usr/bin/env python3
"""Save and restore positions of currently open Windows application windows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    save = commands.add_parser("save")
    save.add_argument("profile", type=Path)
    restore = commands.add_parser("restore")
    restore.add_argument("profile", type=Path)
    args = parser.parse_args()

    try:
        import pygetwindow as gw
    except ImportError:
        print("Install the Windows window helper: py -m pip install pygetwindow")
        return 2

    profile = args.profile.expanduser()
    if args.action == "save":
        windows = []
        for window in gw.getAllWindows():
            title = window.title.strip()
            if title and window.width > 0 and window.height > 0:
                windows.append({"title": title, "left": window.left, "top": window.top, "width": window.width, "height": window.height})
        profile.parent.mkdir(parents=True, exist_ok=True)
        profile.write_text(json.dumps(windows, indent=2) + "\n", encoding="utf-8")
        print(f"Saved {len(windows)} window(s) to {profile}")
        return 0

    if not profile.is_file():
        print(f"Profile not found: {profile}")
        return 2
    try:
        saved = json.loads(profile.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"Could not read profile: {error}")
        return 2

    current = gw.getAllWindows()
    restored = 0
    for item in saved:
        match = next((window for window in current if item["title"].casefold() in window.title.casefold()), None)
        if match is None:
            continue
        try:
            if match.isMinimized:
                match.restore()
            match.moveTo(item["left"], item["top"])
            match.resizeTo(item["width"], item["height"])
            restored += 1
        except Exception as error:
            print(f"Could not restore {item['title']}: {error}")
    print(f"Restored {restored} open window(s). Launch missing apps and browser tabs yourself, then run restore again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
