"""Build the teacher review sheet of auto-extracted question-answer candidates.

Run:  python scripts/make_candidates.py [--per-group 25]
Writes data/qa/candidates_auto.jsonl (all rows) and research/candidate_review.csv (a balanced
batch for teachers). The teacher fills 'status' with accept, edit or reject; for edit they
type the fixed text in edited_question / edited_answer. Then run scripts/apply_review.py.
"""
import argparse
import csv
import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bfutures import candidates, config

COLUMNS = ["id", "class", "subject", "medium", "source_book", "page", "question", "answer",
           "status", "edited_question", "edited_answer", "reviewer"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-group", type=int, default=25, help="rows per class/subject/medium")
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    rows = candidates.extract()
    config.write_jsonl(config.QA / "candidates_auto.jsonl", rows)
    groups = defaultdict(list)
    for r in rows:
        groups[r["class"], r["subject"], r["medium"]].append(r)
    rng, batch = random.Random(args.seed), []
    for key in sorted(groups):
        batch += rng.sample(groups[key], min(args.per_group, len(groups[key])))
    path = config.RESEARCH / "candidate_review.csv"
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(batch)
    print(f"{len(rows)} candidates found; {len(batch)} put in {path.name} for review")


if __name__ == "__main__":
    main()
