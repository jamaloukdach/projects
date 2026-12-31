#!/usr/bin/env python3
"""Convert images, media, or office documents with local tools."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
import argparse


IMAGE = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
MEDIA = {".aac", ".flac", ".m4a", ".mkv", ".mov", ".mp3", ".mp4", ".ogg", ".wav", ".webm"}
DOCUMENT = {".doc", ".docx", ".odt", ".pdf", ".ppt", ".pptx", ".rtf", ".txt", ".xls", ".xlsx"}


def find_binary(*names: str) -> str | None:
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    source = args.source.expanduser()
    destination = args.destination.expanduser()
    if not source.is_file():
        print(f"Input file not found: {source}")
        return 2
    if source.resolve() == destination.resolve():
        print("Input and output paths must be different.")
        return 2
    suffix = destination.suffix.lower()

    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix.lower() in IMAGE and suffix in IMAGE:
            try:
                from PIL import Image
            except ImportError:
                print("Install Pillow for image conversion: py -m pip install Pillow")
                return 2
            with Image.open(source) as image:
                if suffix in {".jpg", ".jpeg"} and image.mode not in {"RGB", "L"}:
                    image = image.convert("RGB")
                image.save(destination)
        elif source.suffix.lower() in MEDIA or suffix in MEDIA:
            ffmpeg = find_binary("ffmpeg")
            if not ffmpeg:
                print("Install FFmpeg and add it to PATH for audio/video conversion.")
                return 2
            subprocess.run([ffmpeg, "-nostdin", "-y", "-i", str(source), str(destination)], check=True)
        elif source.suffix.lower() in DOCUMENT and suffix in DOCUMENT:
            office = find_binary("soffice", "libreoffice")
            if not office:
                print("Install LibreOffice for document conversion.")
                return 2
            with tempfile.TemporaryDirectory() as temp:
                subprocess.run(
                    [office, "--headless", "--convert-to", suffix.lstrip("."), "--outdir", temp, str(source)],
                    check=True,
                )
                generated = Path(temp) / f"{source.stem}{suffix}"
                if not generated.is_file():
                    print(f"Converter did not create {generated.name}.")
                    return 2
                os.replace(generated, destination)
        else:
            print("Unsupported conversion pair. Use image formats, audio/video formats, or LibreOffice documents.")
            return 2
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"Conversion failed: {error}")
        return 1

    print(f"Created {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
