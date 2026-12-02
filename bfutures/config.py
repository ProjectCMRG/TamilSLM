"""Paths and small shared helpers."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
QA = ROOT / "data" / "qa"
RESEARCH = ROOT / "research"
RESULTS = RESEARCH / "results"
CHUNKS = PROCESSED / "chunks.jsonl"


def utf8_console():
    """Windows consoles may default to a legacy code page; force UTF-8."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def load_books():
    data = json.loads((ROOT / "configs" / "books.json").read_text(encoding="utf-8"))
    return {b["id"]: b for b in data["books"]}


def read_jsonl(path):
    with open(path, encoding="utf-8-sig") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
