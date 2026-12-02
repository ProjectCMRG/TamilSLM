"""Check and sort manually downloaded textbook PDFs into data/raw/<book-id>.pdf."""
import hashlib
import json
import re
import shutil
from pathlib import Path

from . import config

ROMAN = {"i": 1, "ii": 2, "iii": 3}


def guess_id(filename, books):
    """Return a book id only when class, subject, medium and term are all unambiguous."""
    name = Path(filename).stem.lower()
    if name in books:
        return name
    name = re.sub(r"www\.\S+", " ", name)
    name = re.sub(r"[_\-.()\[\]]+", " ", name)

    classes = set(re.findall(r"(?:class|std|standard)\s*([678])(?!\d)", name))
    classes |= set(re.findall(r"(?<!\d)([678])\s*(?:th|std)\b", name))
    subjects = set()
    if re.search(r"\bmaths?\b|mathematics|கணக்கு|கணிதம்", name):
        subjects.add("maths")
    if re.search(r"(?<!social )\bscience\b|(?<!சமூக )அறிவியல்", name):
        subjects.add("science")
    mediums = set()
    if re.search(r"\btamil\b|\btm\b|தமிழ்", name):
        mediums.add("ta")
    if re.search(r"\benglish\b|\bem\b|ஆங்கில", name):
        mediums.add("en")
    terms = {int(ROMAN.get(t, t)) for t in re.findall(r"term\s*(iii|ii|i|[123])\b", name)}

    if not (len(classes) == len(subjects) == len(mediums) == 1):
        return None
    c, s, m = int(classes.pop()), subjects.pop(), mediums.pop()
    matches = [b for b in books.values()
               if (b["class"], b["subject"], b["medium"]) == (c, s, m)
               and (b["term"] == 0 or b["term"] in terms)]
    return matches[0]["id"] if len(matches) == 1 else None


def inspect_pdf(path):
    path = Path(path)
    with open(path, "rb") as f:
        if f.read(5) != b"%PDF-":
            raise ValueError("not a PDF (often a saved web or sign-in page)")
    import pymupdf
    with pymupdf.open(path) as doc:
        pages = doc.page_count
    return {"pages": pages, "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def _inventory():
    p = config.RAW / "inventory.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def add(path, book_id):
    """Copy one PDF into data/raw. Never overwrites and never moves the original."""
    books = config.load_books()
    if book_id not in books:
        raise ValueError(f"unknown book id {book_id}")
    info = inspect_pdf(path)
    inv = _inventory()
    twin = next((k for k, v in inv.items() if v["sha256"] == info["sha256"]), None)
    if twin:
        raise ValueError(f"same file is already imported as {twin}")
    dest = config.RAW / f"{book_id}.pdf"
    if dest.exists():
        raise ValueError(f"{dest.name} already exists; delete it first to replace it")
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    inv[book_id] = {**info, "original_name": Path(path).name}
    (config.RAW / "inventory.json").write_text(
        json.dumps(inv, indent=1, ensure_ascii=False), encoding="utf-8")
    return info


def import_folder(folder):
    books = config.load_books()
    pdfs = sorted(p for p in Path(folder).expanduser().rglob("*") if p.suffix.lower() == ".pdf")
    if not pdfs:
        print("No PDF files found in that folder.")
    for pdf in pdfs:
        book_id = guess_id(pdf.name, books)
        if not book_id:
            print(f"UNSORTED  {pdf.name}\n          use: python bf.py books add \"{pdf}\" <book-id>")
            continue
        try:
            if (config.RAW / f"{book_id}.pdf").exists():
                print(f"PRESENT   {book_id} was imported earlier")
                continue
            info = add(pdf, book_id)
            print(f"ADDED     {pdf.name} -> {book_id} ({info['pages']} pages)")
        except ValueError as e:
            print(f"SKIPPED   {pdf.name}: {e}")
    status()


def status():
    books = config.load_books()
    have = [i for i in books if (config.RAW / f"{i}.pdf").exists()]
    missing = [i for i in books if i not in have]
    print(f"\nTextbooks present: {len(have)} of {len(books)}")
    for i in missing:
        print(f"  missing {i}")
    return have, missing
