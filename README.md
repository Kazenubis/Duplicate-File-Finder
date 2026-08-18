# Duplicate File Finder

A local web GUI that scans a folder for byte-identical files — compared by
SHA-256 content hash, not filename — and shows exactly how much disk space
you'd reclaim by keeping just one copy of each.

![Duplicate File Finder showing a 3-file duplicate group and reclaimable space](screenshots/main.png)

## Features

- Groups files by SHA-256 hash so renamed-but-identical copies are still caught
- Cheap prefilter: only hashes files that share a file size with at least one other file, since files of different sizes can never be duplicates — avoids hashing an entire large tree unnecessarily
- Shows reclaimable space per scan, human-readable (`24 B`, `1.4 MB`, etc.)
- Read-only by design in the GUI — no one-click delete on a folder scan. Actual deletion is a deliberate, explicit CLI action (see below), not something that can happen from an accidental click

## Tech Stack

Python 3 · Flask · standard library (`hashlib`, `os`) for the scanning logic

## Getting Started

```bash
git clone https://github.com/Kazenubis/duplicate-file-finder.git
cd duplicate-file-finder
pip install -r requirements.txt
python3 app.py
```

Then open `http://127.0.0.1:5000`, enter a folder path, and scan.

To actually remove duplicates (keeps the alphabetically-first file in each group):

```bash
python3 dedupe.py /path/to/folder --delete
```

Leave off `--delete` first to preview what would be removed — it's a dry run by default.

Run the tests:

```bash
python3 -m unittest test_dedupe.py -v
```

## What I Learned

The size-based prefilter was the interesting part: hashing every file in a
big directory tree is wasteful when the vast majority of files have no
duplicate at all. Grouping by file size first — a cheap `os.path.getsize`
call — and only hashing within groups that already have 2+ files cuts the
expensive work down to just the files that could possibly be duplicates.
The other deliberate choice was keeping deletion out of the web UI
entirely: a folder-scan-and-delete tool is genuinely useful, but a button
that deletes files from a web form is one misclick away from a bad day —
routing actual deletion through an explicit CLI flag keeps the destructive
action a conscious decision, not a click.
