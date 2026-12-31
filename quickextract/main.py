#!/usr/bin/env python3
"""Preview and safely extract ZIP or TAR archives into their own folders."""

from __future__ import annotations

import argparse
import shutil
import tarfile
import zipfile
from pathlib import Path


def safe_target(root: Path, name: str) -> Path | None:
    candidate = (root / name).resolve()
    if candidate == root or candidate.is_relative_to(root):
        return candidate
    return None


def output_folder(base: Path, archive: Path) -> Path:
    name = archive.name
    for suffix in (".tar.gz", ".tar.bz2", ".tar.xz", ".tgz", ".zip", ".tar", ".gz"):
        if name.lower().endswith(suffix):
            name = name[: -len(suffix)]
            break
    candidate = base / name
    index = 1
    while candidate.exists():
        candidate = base / f"{name} ({index})"
        index += 1
    return candidate


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--to", type=Path, default=Path("."))
    parser.add_argument("--apply", action="store_true", help="extract after preview")
    args = parser.parse_args()
    archive = args.archive.expanduser()
    base = args.to.expanduser()
    if not archive.is_file() or archive.is_symlink():
        print(f"Archive not found or is a symbolic link: {archive}")
        return 2
    if not base.is_dir():
        print(f"Destination folder does not exist: {base}")
        return 2
    target_root = output_folder(base.resolve(), archive.resolve())
    members: list[tuple[str, bool]] = []

    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as bundle:
                for info in bundle.infolist():
                    target = safe_target(target_root, info.filename)
                    if target is None:
                        print(f"Blocked unsafe path: {info.filename}")
                        return 2
                    members.append((info.filename, info.is_dir()))
        elif tarfile.is_tarfile(archive):
            with tarfile.open(archive, "r:*") as bundle:
                for info in bundle.getmembers():
                    if not (info.isfile() or info.isdir()):
                        print(f"Skipped special archive entry: {info.name}")
                        continue
                    if safe_target(target_root, info.name) is None:
                        print(f"Blocked unsafe path: {info.name}")
                        return 2
                    members.append((info.name, info.isdir()))
        else:
            print("Supported formats: ZIP and TAR.")
            return 2
    except (OSError, tarfile.TarError, zipfile.BadZipFile) as error:
        print(f"Could not read archive: {error}")
        return 2

    for name, is_dir in members:
        print(f"{'folder' if is_dir else 'file':>6}  {name}")
    print(f"\n{len(members)} entries -> {target_root}")
    if not args.apply:
        print("Preview only. Add --apply to extract.")
        return 0

    target_root.mkdir(parents=True)
    try:
        if zipfile.is_zipfile(archive):
            with zipfile.ZipFile(archive) as bundle:
                for info in bundle.infolist():
                    target = safe_target(target_root, info.filename)
                    if target is None:
                        continue
                    if info.is_dir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with bundle.open(info) as source, target.open("wb") as destination:
                        shutil.copyfileobj(source, destination)
        else:
            with tarfile.open(archive, "r:*") as bundle:
                for info in bundle.getmembers():
                    target = safe_target(target_root, info.name)
                    if target is None or not (info.isfile() or info.isdir()):
                        continue
                    if info.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    source = bundle.extractfile(info)
                    if source is not None:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        with source, target.open("wb") as destination:
                            shutil.copyfileobj(source, destination)
    except (OSError, tarfile.TarError, zipfile.BadZipFile) as error:
        print(f"Extraction stopped: {error}")
        return 1
    print("Extraction complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
