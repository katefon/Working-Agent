"""Apply layout rules to a copy of the Mac-authored presentation.

The source must be the uploaded file, not a deck this script already wrote.
The destination is templates/corporate-minimal.pptx. A preview with one
extra slide of each layout is written under previews/ and is gitignored.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from powerpoint.base_template import apply_base_template, write_preview


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: apply_base_template.py SOURCE.pptx")
    source = Path(sys.argv[1])
    destination = ROOT / "templates" / "corporate-minimal.pptx"
    notes = apply_base_template(source, destination, ROOT / "config")
    preview = ROOT / "previews" / "layout-preview.pptx"
    write_preview(destination, preview)
    print(notes)
    print(f"template={destination}")
    print(f"preview={preview}")


if __name__ == "__main__":
    main()
