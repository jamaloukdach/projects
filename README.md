# Projects

A set of small Python tools for repetitive file and desktop tasks. Each project is an independent command-line MVP.

## Projects

| Project | First version |
| --- | --- |
| **SmartFolder** | Sorts files into type folders using content signatures, with preview and an explicit apply option. |
| **FileTwin** | Finds exact duplicates and similar text; optional Pillow support finds visually similar images. |
| **AutoRename** | Suggests names from file signatures and the first line of text files; preview first. |
| **Clipboard Intelligence** | Watches plain-text clipboard changes on Windows, labels common values, and stores clips in a local SQLite database. |
| **Desktop Janitor** | Reports old or large files for review. It does not delete anything. |
| **Universal Converter** | One command for image, media, and office document conversion through installed local tools. |
| **WindowPilot** | Saves and restores positions of currently open Windows application windows. |
| **Screenshot Brain** | OCRs screenshots and searches their text in a local database. |
| **QuickExtract** | Previews and extracts ZIP or TAR archives into a new folder, with path traversal checks. |
| **Offline Search** | Indexes local text files and searches them offline with SQLite FTS5. The first version uses keyword search. |

## Run a project

Install Python 3.9 or newer. From this repository's folder, run a tool with:

```powershell
py -3 .\smartfolder\main.py --help
```

Each project has its own command and help screen. File-moving, renaming, and extraction tools preview first and require `--apply` to make changes.

## Optional dependencies

Only install what the project you want needs:

```powershell
py -3 -m pip install Pillow
py -3 -m pip install pygetwindow
py -3 -m pip install pytesseract Pillow
```

- Pillow enables similar-image checks in FileTwin and image conversion in Universal Converter.
- WindowPilot uses PyGetWindow and works on Windows.
- Screenshot Brain uses Pillow and pytesseract; install the Tesseract OCR program separately and make sure it is available on PATH.
- Universal Converter also uses FFmpeg for audio/video and LibreOffice for office documents. Install either tool separately and add it to PATH.
- Clipboard Intelligence reads plain-text clipboard data through Python's tkinter. Its history is stored locally in the database file you choose (the default is in your user profile).

## Example commands

```powershell
py -3 .\smartfolder\main.py "$env:USERPROFILE\Downloads"
py -3 .\filetwin\main.py "$env:USERPROFILE\Pictures"
py -3 .\autorename\main.py "$env:USERPROFILE\Downloads"
py -3 .\desktop-janitor\main.py "$env:USERPROFILE\Downloads" --older-than 30 --larger-than-mb 250
py -3 .\quickextract\main.py ".\sample.zip" --to "$env:USERPROFILE\Downloads"
py -3 .\offline-search\main.py index "$env:USERPROFILE\Documents"
py -3 .\offline-search\main.py search "invoice renewal"
```

For any tool with `--apply`, review its preview once before scheduling it in Windows Task Scheduler. Clipboard Intelligence stores clipboard text locally, so start its watcher only when you want to build that history. The Janitor and search tools only report or index; neither removes files.
