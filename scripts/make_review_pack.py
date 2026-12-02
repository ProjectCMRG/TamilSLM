"""Make a human-check pack: page images plus the extracted text, so a Tamil reader can mark errors.

Usage: python scripts/make_review_pack.py [pages_per_book] [seed]
Writes research/review_pack/<book>_p<page>.png and review_sheet.csv (fill in the last columns).
Only Tamil books are sampled. The seed makes the sample repeatable.
"""
import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bfutures import config


def main(per_book=3, seed=2026):
    import pymupdf
    rng = random.Random(seed)
    out = config.RESEARCH / "review_pack"
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in sorted(config.INTERIM.glob("*-ta-*.jsonl")):
        pages = [p for p in config.read_jsonl(path) if p["quality"] == "ok"]
        with pymupdf.open(config.RAW / f"{path.stem}.pdf") as doc:
            for page in sorted(rng.sample(pages, min(per_book, len(pages))), key=lambda p: p["page"]):
                name = f"{path.stem}_p{page['page']}"
                doc[page["page"] - 1].get_pixmap(dpi=110).save(out / f"{name}.png")
                rows.append({"image": f"{name}.png", "extracted_text": page["text"],
                             "letters_checked": "", "letters_wrong": "", "notes": ""})
    with open(config.RESEARCH / "review_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} pages in {out}")


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]))
