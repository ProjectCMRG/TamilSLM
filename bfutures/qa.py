"""Import, validate and split question-answer datasets."""
import csv
import hashlib
from collections import Counter
from pathlib import Path

from . import config
from .textutil import normalise, tamil_share

REQUIRED = ["id", "class", "subject", "medium", "chapter", "type", "question", "answer"]
OPTIONAL = ["source_book", "page", "reviewed_by", "origin"]
ALLOWED = {"subject": {"maths", "science"}, "medium": {"ta", "en", "bi"},
           "type": {"explain", "short", "numeric", "mcq"}}


def load(path):
    path = Path(path)
    if path.suffix.lower() == ".csv":
        with open(path, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    return config.read_jsonl(path)


def validate(rows):
    books = config.load_books()
    clean, errors, ids, questions = [], [], set(), set()
    for n, raw in enumerate(rows, 1):
        row = {k: normalise(str(raw.get(k) if raw.get(k) is not None else "")).strip()
               for k in REQUIRED + OPTIONAL}
        problems = [f"missing {k}" for k in REQUIRED if not row[k]]
        problems += [f"bad {k} '{row[k]}'" for k, ok in ALLOWED.items() if row[k] and row[k] not in ok]
        if row["class"] not in {"6", "7", "8"}:
            problems.append("class must be 6, 7 or 8")
        if not row["chapter"].isdigit():
            problems.append("chapter must be a number")
        if row["page"] and not row["page"].isdigit():
            problems.append("page must be a number")
        if row["source_book"] and row["source_book"] not in books:
            problems.append("unknown source_book")
        if row["medium"] == "ta" and tamil_share(row["question"]) < 0.5:
            problems.append("medium is ta but the question is not mainly Tamil")
        key = " ".join(row["question"].lower().split())
        if row["id"] in ids:
            problems.append("duplicate id")
        if key and key in questions:
            problems.append("duplicate question")
        ids.add(row["id"])
        questions.add(key)
        if problems:
            errors.append(f"row {n} ({row['id'] or '?'}): " + "; ".join(problems))
        else:
            row["class"] = int(row["class"])
            clean.append(row)
    return clean, errors


def group_of(row):
    # Chapter is numbered per book: include the term so term books do not collide.
    book = row.get("source_book", "")
    term = book.split("-")[1] if book else ""
    # Medium is left out on purpose: Tamil and English versions of a chapter stay together.
    return f"{row['class']}/{row['subject']}/{term}/{int(row['chapter'])}"


def split(rows, seed="bf-2026"):
    """80/10/10 by whole chapter, so test questions come from unseen chapters."""
    groups = sorted({group_of(r) for r in rows},
                    key=lambda g: hashlib.sha256((seed + g).encode()).hexdigest())
    if len(groups) < 3:
        raise ValueError("need questions from at least 3 chapters to split")
    n_test = max(1, round(len(groups) * 0.1))
    n_val = max(1, round(len(groups) * 0.1))
    part = {g: "test" for g in groups[:n_test]}
    part.update({g: "val" for g in groups[n_test:n_test + n_val]})
    out = {"train": [], "val": [], "test": []}
    for r in rows:
        out[part.get(group_of(r), "train")].append(r)
    return out


def prepare(paths):
    rows = [r for p in paths for r in load(p)]
    clean, errors = validate(rows)
    for e in errors[:50]:
        print("ERROR", e)
    if errors:
        raise SystemExit(f"{len(errors)} bad rows. Fix them and run again; nothing was written.")
    if any(not r["source_book"] for r in clean):
        print("WARNING: rows without source_book are grouped by chapter number only.")
    parts = split(clean)
    for name, items in parts.items():
        config.write_jsonl(config.QA / "splits" / f"{name}.jsonl", items)
        print(f"{name}: {len(items)} rows, {dict(Counter(r['medium'] for r in items))}")
    unreviewed = sum(not r["reviewed_by"] for r in clean)
    if unreviewed:
        print(f"WARNING: {unreviewed} rows have no reviewer. Have a teacher check them before reporting results.")
