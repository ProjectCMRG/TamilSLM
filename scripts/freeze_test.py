"""Record SHA-256 checksums of the train, val and test files so any later change is visible.

Usage: python scripts/freeze_test.py
Writes research/results/split_checksums.txt. Run it once when a test set is final, keep the
file, and never tune on test rows. The checksum of today's pilot files is a record only: the
pilot rows are unreviewed drafts and must not be reported as results.
"""
import hashlib
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bfutures import config


def main():
    lines = [f"Checksums written {date.today().isoformat()}"]
    for name in ("train", "val", "test"):
        path = config.QA / "splits" / f"{name}.jsonl"
        lines.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}.jsonl  "
                     f"{len(config.read_jsonl(path))} rows")
    out = config.RESULTS / "split_checksums.txt"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
