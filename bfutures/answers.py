"""Question-answer rows from chapter answer pages copied as text from an answers website.

File name says where it belongs:  c6-t1-en-science-ch1.txt  (class, term, medium, subject, chapter).
Add '-images' to the name (c6-t1-en-science-ch1-images.txt) for items typed in from screenshots.
The page has two kinds of block:
  'Question 3.' <text> 'Answer:' <text>             one question with its answer
  '1. item' ... 'Answer:' '1. result' ...           a numbered list answered item by item
Everything is a candidate for review; nothing here is checked against the textbook.
"""
import re
import unicodedata
from pathlib import Path

from . import chapters, config, engine
from .textutil import normalise, words

NAME = re.compile(r"^(c(\d)-t(\d|all)-(en|ta)-(maths|science))-ch(\d+)(-images)?$")
SECTION = re.compile(r"^(XII|XI|X|IX|VIII|VII|VI|IV|V|III|II|I)\.\s*(.+)$")
QUESTION = re.compile(r"^(?:Question|வினா)\s+(\d+)\.?\s*$")
ANSWER = re.compile(r"^(?:Answer|Solution|விடை|தீர்வு)\s*:?\s*$")
ITEM = re.compile(r"^(\d+)\.\s+(.*\S)\s*$")
LEAD = re.compile(r"^[-–]\s*(?=\d)")
KINDS = (("choose", "mcq"), ("solve", "numeric"), ("calculate", "numeric"), ("detail", "explain"), ("தேர்ந்தெடு", "mcq"),
         ("தீர்க்க", "numeric"), ("விரிவ", "explain"))
SKIP = ("tamilnadu samacheer", "tn board", "typed by the assistant", "document:", "samacheer kalvi", "samacheer guru")


def kind(title):
    low = title.lower()
    return next((k for key, k in KINDS if key in low), "short")


INVISIBLE = dict.fromkeys(range(0x2060, 0x2065))  # invisible math marks some pages put between letters


def plain(text):
    """Math-italic letters (from copied equations) back to ordinary letters; invisible marks removed."""
    text = text.translate(INVISIBLE)
    return "".join(unicodedata.normalize("NFKC", c) if 0x1D400 <= ord(c) <= 0x1D7FF else c for c in text)


def clean(lines):
    return " ".join(" ".join(plain(line).split()) for line in lines if line.strip())


def parse(text):
    """[(part, roman, title, number, question, answer, type)] from one copied page."""
    out, part, section = [], "tb", None
    block = None  # {'q': [...], 'a': [...], 'n': int, 'mode': ...}

    def close():
        nonlocal block
        if block and block["q"] and block["a"]:
            out.append((part, *section, block["n"], clean(block["q"]), clean(block["a"]), kind(section[1])))
        block = None

    def numbered(lines):
        """{number: text}; a line without a number continues the item before it."""
        found, last = {}, None
        for line in lines:
            m = ITEM.match(line)
            if m:
                last = int(m[1])
                found[last] = m[2]
            elif last is not None:
                found[last] += " " + line
        return found

    def pair_list(lines_q, lines_a, n0):
        qs, ans = numbered(lines_q), numbered(lines_a)
        for number in sorted(qs):
            if number in ans:
                lead = "Complete the sentence" if "grid" in section[1].lower() else section[1].rstrip(":. ")
                out.append((part, *section, number, f"{lead}: {qs[number]}",
                            LEAD.sub("", ans[number]).rstrip(), kind(section[1])))

    lines, i = [ln.strip() for ln in normalise(text).splitlines()], 0
    pending = None  # numbered-list block waiting for its answer lines
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line:
            continue
        if "Questions and Answers" in line:
            close()
            if pending:
                pair_list(*pending, 0)
                pending = None
            part, section = ("add" if "Additional" in line else "tb"), None
            continue
        if line.lower().startswith(SKIP):  # page title and repeated footer lines
            continue
        head = SECTION.match(line)
        if head:
            close()
            if pending:
                pair_list(*pending, 0)
                pending = None
            section = (head[1], head[2].strip())
            block = None
            continue
        if section is None:
            continue
        q = QUESTION.match(line)
        if q:
            close()
            if pending:
                pair_list(*pending, 0)
                pending = None
            block = {"n": int(q[1]), "q": [], "a": None, "mode": "q"}
            continue
        if ANSWER.match(line):
            if block and block["mode"] == "q":
                block["a"] = []
            elif block and block["q"] and any(ITEM.match(ln) for ln in block["q"]):
                pending = (block["q"], [])  # numbered list: its answers follow, item by item
                block = None
            elif block and block["q"]:
                block["a"] = []
            continue
        if pending is not None:
            pending[1].append(line)
            continue
        if block is None:
            block = {"n": len([o for o in out if o[1] == section[0] and o[0] == part]) + 1, "q": [], "a": None,
                     "mode": "single"}
        if block["a"] is None:
            block["q"].append(line)
        elif block["mode"] == "single":
            block["a"].append(line)  # one-line answer in sections without 'Question N.' labels
            close()
        else:
            block["a"].append(line)
    close()
    if pending:
        pair_list(*pending, 0)
    return out


def smooth(found, order):
    """Chapter number for every page: a recognised number counts only if it is the current chapter or the
    next one; anything else (0, 43, a missing number) keeps the chapter before it. Pages before the first
    recognised chapter belong to chapter 1 (front matter and the start of chapter 1)."""
    cur, out = 1, {}
    for page in order:
        number = found.get(page)
        if number in (cur, cur + 1):
            cur = number
        out[page] = cur
    return out


def rows_for(path):
    path = Path(path)
    m = NAME.match(path.stem)
    if not m:
        raise ValueError(f"{path.name}: name must look like c6-t1-en-science-ch1.txt")
    book, cls, medium, subject, chapter, images = m[1], int(m[2]), m[4], m[5], int(m[6]), bool(m[7])
    pages = []
    interim = config.INTERIM / f"{book}.jsonl"
    if interim.exists():
        pages = config.read_jsonl(interim)
        found = smooth(chapters.chapters(pages), [p["page"] for p in pages])
        pages = [p for p in pages if p["quality"] == "ok" and found[p["page"]] == chapter]
    rows = []
    for part, roman, title, number, question, answer, kind_ in parse(path.read_text(encoding="utf-8")):
        wanted = set(words(question + " " + answer))
        explain = [p for p in pages if not engine.is_exercise(p["text"])] or pages  # prefer explanatory pages
        page = max(explain, key=lambda p: len(wanted & set(words(p["text"]))), default=None)
        rows.append({"id": f"ans-{book}-ch{chapter}-{part}-{roman}-{number}{'-img' if images else ''}", "class": cls, "subject": subject,
                     "medium": medium, "chapter": chapter, "type": kind_, "question": question,
                     "answer": answer.rstrip(), "source_book": book, "page": page["page"] if page else "",
                     "reviewed_by": "", "pattern": "book-back",
                     "origin": ("typed from screenshots of an answers website; " if images else
                                "copied from an answers website; ") + "private study copy; page guessed by word match; not reviewed"})
    return rows


def extract():
    rows = []
    for path in sorted((config.RAW / "answers").glob("*.txt")):
        rows += rows_for(path)
    return rows
