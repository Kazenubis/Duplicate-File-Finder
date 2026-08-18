"""
Duplicate File Finder — core logic.
Finds duplicate files by content (SHA-256), not name. Cheap prefilter: only
hashes files that share a size with at least one other file, since two files
of different size can never be identical — this avoids hashing every file
in a large tree up front.
"""

import hashlib
import os
from collections import defaultdict


def hash_file(path, chunk_size=65536):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def find_duplicates(root_dir):
    """Returns {sha256: [file_path, ...]} for every group of 2+ identical files."""
    by_size = defaultdict(list)
    for dirpath, _dirs, filenames in os.walk(root_dir):
        for name in filenames:
            path = os.path.join(dirpath, name)
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            by_size[size].append(path)

    by_hash = defaultdict(list)
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue  # unique size — can't have a duplicate, skip hashing entirely
        for path in paths:
            try:
                digest = hash_file(path)
            except OSError:
                continue
            by_hash[digest].append(path)

    return {h: paths for h, paths in by_hash.items() if len(paths) > 1}


def reclaimable_space(duplicates):
    """Bytes that would be freed by keeping one copy per group and removing the rest."""
    total = 0
    for paths in duplicates.values():
        if not paths:
            continue
        try:
            size = os.path.getsize(paths[0])
        except OSError:
            continue
        total += size * (len(paths) - 1)
    return total


def plan_deletions(duplicates):
    """For each group, keeps the alphabetically-first path and marks the rest
    for removal — deterministic so a dry-run preview matches the real run."""
    to_delete = []
    for paths in duplicates.values():
        ordered = sorted(paths)
        to_delete.extend(ordered[1:])
    return to_delete


def delete_files(paths):
    deleted = []
    for path in paths:
        try:
            os.remove(path)
            deleted.append(path)
        except OSError:
            continue
    return deleted


def human_size(num_bytes):
    for unit in ("B", "KB", "MB", "GB"):
        if num_bytes < 1024:
            return f"{num_bytes:.0f} {unit}" if unit == "B" else f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Find (and optionally delete) duplicate files.")
    parser.add_argument("folder", help="Folder to scan")
    parser.add_argument("--delete", action="store_true",
                         help="Actually delete duplicates (keeps the alphabetically-first copy in each group)")
    args = parser.parse_args()

    duplicates = find_duplicates(args.folder)
    if not duplicates:
        print("No duplicates found.")
        return

    to_delete = plan_deletions(duplicates)
    print(f"{len(duplicates)} duplicate group(s), {human_size(reclaimable_space(duplicates))} reclaimable.")
    for path in to_delete:
        print(f"  {'DELETED' if args.delete else 'would delete'}: {path}")

    if args.delete:
        deleted = delete_files(to_delete)
        print(f"Deleted {len(deleted)} file(s).")
    else:
        print("\nDry run — nothing was deleted. Re-run with --delete to actually remove these files.")


if __name__ == "__main__":
    main()
