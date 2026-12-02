"""PDF to page text, with per-page quality checks, then to search chunks."""
import csv
import re
import shutil
import subprocess

from . import config, tamilpdf, textutil
from .textutil import normalise, tamil_share

# A Tamil vowel sign or pulli must follow a consonant; anything else is broken text.
SIGN = re.compile(r"[\u0bbe-\u0bcd]")
ORPHAN = re.compile(r"(?<![\u0b95-\u0bb9])[\u0bbe-\u0bcd]")


def quality(text, medium):
    stripped = text.strip()
    if len(stripped) < 40:
        return "empty"
    bad = sum(ch == "\ufffd" or "\ue000" <= ch <= "\uf8ff" for ch in stripped)
    if bad / len(stripped) > 0.02:
        return "suspect_encoding"
    if medium == "ta":
        if tamil_share(stripped) < 0.5:
            return "suspect_encoding"
        signs = len(SIGN.findall(stripped))
        if signs and len(ORPHAN.findall(stripped)) / signs > 0.02:
            return "suspect_encoding"
    return "ok"


def ocr_page(page, medium):
    lang = "tam+eng" if medium == "ta" else "eng"
    png = page.get_pixmap(dpi=300).tobytes("png")
    run = subprocess.run(["tesseract", "stdin", "stdout", "-l", lang],
                         input=png, capture_output=True, check=True)
    return run.stdout.decode("utf-8", errors="replace")


def check_ocr(mediums):
    if not shutil.which("tesseract"):
        raise SystemExit("OCR needs Tesseract on PATH. See docs/SETUP.md.")
    have = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True,
                          check=True).stdout.split()
    need = {"eng"} | ({"tam"} if "ta" in mediums else set())
    if need - set(have):
        raise SystemExit(f"Tesseract language data missing: {', '.join(sorted(need - set(have)))}")


def extract(ocr=False):
    import pymupdf
    books = config.load_books()
    present = [b for i, b in books.items() if (config.RAW / f"{i}.pdf").exists()]
    if not present:
        raise SystemExit("No textbooks in data/raw. Run: python bf.py books import <folder>")
    if ocr:
        check_ocr({b["medium"] for b in present})
    report = []
    for book in present:
        pages, counts = [], {"ok": 0, "empty": 0, "suspect_encoding": 0, "ocr": 0}
        fonts = {}
        with pymupdf.open(config.RAW / f"{book['id']}.pdf") as doc:
            for number, page in enumerate(doc, start=1):
                # Reads in drawing order (keeps columns apart) and repairs the Tamil fonts.
                text, method = tamilpdf.page_text(page, fonts), "page-reader"
                verdict = quality(text, book["medium"])
                if ocr and verdict != "ok":
                    candidate = normalise(ocr_page(page, book["medium"]))
                    if quality(candidate, book["medium"]) == "ok":
                        text, verdict, method = candidate, "ok", "ocr"
                        counts["ocr"] += 1
                counts[verdict] += 1
                pages.append({"book": book["id"], "page": number, "quality": verdict,
                              "method": method, "text": text})
        config.write_jsonl(config.INTERIM / f"{book['id']}.jsonl", pages)
        report.append({"book": book["id"], "pages": len(pages), **counts})
        print(f"{book['id']}: {counts}")
    config.RESULTS.mkdir(parents=True, exist_ok=True)
    with open(config.RESULTS / "extraction_report.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=report[0].keys())
        writer.writeheader()
        writer.writerows(report)
    return report


def running_heads(pages):
    """Header and footer lines of one book: page numbers and lines that repeat (ignoring
    digits) at the top or bottom of many pages, such as '54 அறிவியல்'."""
    def edges(text):
        lines = [x for x in text.split("\n") if x.strip()]
        return lines[:2] + lines[-2:]

    seen = {}
    for page in pages:
        for line in set(edges(page["text"])):
            key = re.sub(r"\d+", "", line).strip()
            seen[key] = seen.get(key, 0) + 1
    limit = max(4, len(pages) // 12)
    return {key for key, n in seen.items() if n >= limit and len(key.split()) <= 8}


def clean_page(text, heads):
    """Remove page numbers and running heads from the first and last two lines of a page."""
    lines = text.split("\n")
    drop = set()
    for i in list(range(min(2, len(lines)))) + list(range(max(0, len(lines) - 2), len(lines))):
        line = lines[i].strip()
        if re.fullmatch(r"\d{1,3}", line) or re.sub(r"\d+", "", line).strip() in heads:
            drop.add(i)
    return "\n".join(line for i, line in enumerate(lines) if i not in drop)


def split_text(text, size=130, hard=200):
    """Chunks that start and end at sentence boundaries, about `size` words each, with the
    last sentence repeated at the start of the next chunk. A sentence longer than `hard`
    words (formula soup) is cut at word boundaries."""
    units = []
    for sentence in textutil.sentences(text):
        w = sentence.split()
        units += [" ".join(w[i:i + hard]) for i in range(0, len(w), hard)]
    chunk, count = [], 0
    for unit in units:
        n = len(unit.split())
        if chunk and count + n > size:
            yield " ".join(chunk)
            chunk, count = ([chunk[-1]], len(chunk[-1].split())) if len(chunk[-1].split()) <= 40 else ([], 0)
        chunk.append(unit)
        count += n
    if chunk:
        yield " ".join(chunk)


def build_chunks():
    """Only pages that passed the quality check are indexed."""
    books = config.load_books()
    chunks = []
    for path in sorted(config.INTERIM.glob("*.jsonl")):
        pages = config.read_jsonl(path)
        heads = running_heads(pages)
        for page in pages:
            if page["quality"] != "ok":
                continue
            book = books[page["book"]]
            for n, piece in enumerate(split_text(clean_page(page["text"], heads))):
                chunks.append({"id": f"{book['id']}:p{page['page']}:{n}", "book": book["id"],
                               "page": page["page"], "class": book["class"],
                               "subject": book["subject"], "medium": book["medium"], "text": piece})
    config.write_jsonl(config.CHUNKS, chunks)
    print(f"Wrote {len(chunks)} chunks to {config.CHUNKS}")
    return chunks
