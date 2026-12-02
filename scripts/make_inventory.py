"""Write research/textbook_inventory.csv: one row per downloaded textbook file.

Usage: python scripts/make_inventory.py textbooks
Columns: book id, kind, file name, size, sha256, pages (PDF), edition text from the file name.
"""
import csv
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bfutures import books, config


def main(folder):
    import pymupdf
    catalogue = config.load_books()
    rows = []
    for path in sorted(Path(folder).rglob("*")):
        kind = path.suffix.lower().lstrip(".")
        if kind not in ("pdf", "epub"):
            continue
        guess = books.guess_id(path.name, catalogue)
        pages = ""
        if kind == "pdf":
            with pymupdf.open(path) as doc:
                pages = len(doc)
        edition = ";".join(re.findall(r"(?:19|20)\d\d(?:-\d\d)?", path.name))
        rows.append({"book": guess or "UNMATCHED", "kind": kind, "file": path.name, "bytes": path.stat().st_size,
                     "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "pages": pages,
                     "years_in_file_name": edition})
    out = config.RESEARCH / "textbook_inventory.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    dup = {}
    for r in rows:
        dup.setdefault(r["sha256"], []).append(f"{r['book']}.{r['kind']}")
    for names in dup.values():
        if len(names) > 1:
            print("IDENTICAL FILES:", ", ".join(names))
    print(f"Wrote {len(rows)} rows to {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "textbooks")
