#!/usr/bin/env python3
"""Report old and large files that may be safe to review for cleanup."""

from __future__ import annotations

import argparse
import os
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path)
    parser.add_argument("--older-than", type=float, default=30, metavar="DAYS")
    parser.add_argument("--larger-than-mb", type=float, default=250, metavar="MB")
    args = parser.parse_args()
    if args.older_than < 0 or args.larger_than_mb < 0:
        print("Thresholds must be non-negative.")
        return 2

    cutoff = time.time() - args.older_than * 86400
    size_limit = int(args.larger_than_mb * 1024 * 1024)
    seen = 0
    for folder in args.folders:
        root = folder.expanduser()
        if not root.is_dir():
            print(f"Skipping missing folder: {root}")
            continue
        print(f"\n{root}:")
        for current, directories, filenames in os.walk(root, followlinks=False):
            current_path = Path(current)
            directories[:] = [name for name in directories if not (current_path / name).is_symlink()]
            for name in filenames:
                path = current_path / name
                try:
                    if path.is_symlink() or not path.is_file():
                        continue
                    stat = path.stat()
                    reasons = []
                    if stat.st_mtime < cutoff:
                        reasons.append(f"older than {args.older_than:g} days")
                    if stat.st_size >= size_limit and size_limit > 0:
                        reasons.append(f"larger than {args.larger_than_mb:g} MB")
                    if reasons:
                        print(f"  {path} ({stat.st_size:,} bytes; {', '.join(reasons)})")
                        seen += 1
                except OSError as error:
                    print(f"  Could not inspect {path}: {error}")
    print(f"\nFound {seen} file(s) worth reviewing. Nothing was deleted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
