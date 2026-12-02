"""Turn a filled-in review sheet into reviewed data.

Run:  python scripts/apply_review.py research/review_by_book/*.csv   (one or more sheets)
Rows marked accept or edit go to data/qa/reviewed.jsonl with reviewed_by set. Rows marked
reject, or left blank, are not used. Then:  python bf.py qa data/qa/reviewed.jsonl
"""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bfutures import config


def apply(sheet, pool):
    by_id = {r["id"]: r for r in pool}
    out, counts = [], {"accept": 0, "edit": 0, "reject": 0, "blank": 0, "unknown": 0, "duplicate": 0}
    seen = set()
    for row in sheet:
        status = (row.get("status") or "").strip().lower()
        base = by_id.get(row["id"])
        if base is None:
            counts["unknown"] += 1
        elif status in ("accept", "edit"):
            counts[status] += 1
            item = dict(base)
            if status == "edit":
                item["question"] = (row.get("edited_question") or "").strip() or item["question"]
                item["answer"] = (row.get("edited_answer") or "").strip() or item["answer"]
            chapter = (row.get("edited_chapter") or "").strip()
            if chapter.isdigit():
                item["chapter"] = chapter
            item["reviewed_by"] = (row.get("reviewer") or "").strip() or "unnamed"
            item.pop("pattern", None)
            item["origin"] = base["origin"].replace("not reviewed", "reviewed; see reviewed_by")
            key = " ".join(item["question"].lower().split())
            if key in seen:  # same question in another class: keep the first, so test never repeats train
                counts[status] -= 1
                counts["duplicate"] += 1
                continue
            seen.add(key)
            out.append(item)
        else:
            counts["reject" if status == "reject" else "blank"] += 1
    return out, counts


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    sheet = []
    for name in sys.argv[1:]:  # one or many sheets, for example research/review_by_book/*.csv
        with open(name, encoding="utf-8-sig", newline="") as f:
            sheet += list(csv.DictReader(f))
    pool = []
    for name in ("candidates_auto.jsonl", "numeric_generated.jsonl", "answers_site.jsonl"):
        if (config.QA / name).exists():
            pool += config.read_jsonl(config.QA / name)
    out, counts = apply(sheet, pool)
    config.write_jsonl(config.QA / "reviewed.jsonl", out)
    print(f"{len(out)} reviewed rows written to data/qa/reviewed.jsonl", counts)


if __name__ == "__main__":
    main()
