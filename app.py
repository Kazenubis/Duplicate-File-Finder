"""
Duplicate File Finder — Flask GUI.
Scans a folder for byte-identical files and shows reclaimable space.
Deletion is intentionally NOT exposed here — see dedupe.py + README for the
explicit, scriptable delete path. A one-click "delete" button on a folder
scan is exactly the kind of thing that's fine until it isn't.
"""

from pathlib import Path

from flask import Flask, render_template, request

import dedupe

app = Flask(__name__)


@app.route("/", methods=["GET", "POST"])
def index():
    folder = request.form.get("folder", "").strip() if request.method == "POST" else ""
    error = None
    groups = None
    total_reclaimable = None

    if request.method == "POST" and folder:
        path = Path(folder).expanduser()
        if not path.is_dir():
            error = f'"{folder}" is not a folder that exists on this machine.'
        else:
            duplicates = dedupe.find_duplicates(str(path))
            total_reclaimable = dedupe.reclaimable_space(duplicates)
            groups = []
            for digest, paths in sorted(duplicates.items(), key=lambda kv: -len(kv[1])):
                size = dedupe.human_size(Path(paths[0]).stat().st_size) if paths else "?"
                groups.append({
                    "hash": digest[:12],
                    "files": sorted(paths),
                    "count": len(paths),
                    "size_each": size,
                })

    return render_template(
        "index.html", folder=folder, error=error, groups=groups,
        total_reclaimable=dedupe.human_size(total_reclaimable) if total_reclaimable else None,
    )


if __name__ == "__main__":
    app.run(debug=True)
