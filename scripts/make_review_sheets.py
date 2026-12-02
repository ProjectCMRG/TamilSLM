"""Write one review sheet per textbook, with every candidate row for that book.

Run:  python scripts/make_review_sheets.py [--done research/candidate_review_completed.csv]
Each sheet (research/review_by_book/<book>.csv) holds definition questions, worked examples
and calculated problems tied to that book, so a reviewer of one class and subject can take a
whole book. Rows already reviewed in an earlier sheet (--done) keep their status and edits.
"""
import argparse
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bfutures import answers, candidates, config

COLUMNS = ["id", "class", "subject", "medium", "chapter", "source_book", "page", "pattern", "question", "answer",
           "status", "edited_question", "edited_answer", "edited_chapter", "reviewer"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--done", nargs="*", default=[], help="earlier completed sheets to carry over")
    args = ap.parse_args()
    rows = candidates.extract()
    config.write_jsonl(config.QA / "candidates_auto.jsonl", rows)
    site = answers.extract()  # chapter answers copied by hand into data/raw/answers/*.txt
    if site:
        config.write_jsonl(config.QA / "answers_site.jsonl", site)
        rows += site
        print(f"{len(site)} rows from copied answer pages")
    numeric = config.QA / "numeric_generated.jsonl"
    if numeric.exists():
        rows += [{**r, "pattern": "calculated"} for r in config.read_jsonl(numeric)]
    done = {}
    for name in args.done:
        with open(name, encoding="utf-8-sig", newline="") as f:
            done.update({r["id"]: r for r in csv.DictReader(f) if (r.get("status") or "").strip()})
    out = config.RESEARCH / "review_by_book"
    for old in sorted(out.glob("*.csv")) if out.exists() else []:  # keep marks made in the review window
        with open(old, encoding="utf-8-sig", newline="") as f:
            done.update({r["id"]: r for r in csv.DictReader(f) if (r.get("status") or "").strip()})
    by_book = defaultdict(list)
    for r in rows:
        by_book[r["source_book"]].append(r)
    out.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    for book, items in sorted(by_book.items()):
        items.sort(key=lambda r: (int(r["chapter"]), int(r["page"] or 0), r["id"]))
        with open(out / f"{book}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
            w.writeheader()
            for r in items:
                prior = done.get(r["id"], {})
                w.writerow({**r, **{k: prior.get(k, "") for k in
                                    ("status", "edited_question", "edited_answer", "edited_chapter", "reviewer")}})
                counts["already reviewed" if prior else "to review"] += 1
        print(f"{book:20} {len(items):4} rows")
    print(dict(counts))


if __name__ == "__main__":
    main()
