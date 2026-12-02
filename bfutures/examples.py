"""Worked examples ('Example 2.1 ... Solution ...') from the maths books as question-answer rows.

The textbook already pairs the question with a full solution, so no question has to be guessed.
Rows that point at a figure, or whose text looks damaged, are left out. Tamil examples keep
the equation-reading problem (P-015), so they need the closest review.
"""
import re

from . import chapters, config
from .extract import clean_page, running_heads
from .textutil import tamil_share

HEAD = re.compile(r"(?m)^(?:Example|எடுத்துக்காட்டு)\s+(\d{1,2}(?:\.\d{1,2})?)\s*:?\s*")
SOLUTION = re.compile(r"(?m)^(?:Solution|தீர்வு)(?![A-Za-z])[:.]?\s*")
STOPS = re.compile(r"(?m)^(?:Try these|Think|Activity|Exercise|Progress Check|Note|Do you know|Thinking Corner|Miscellaneous|"
                   r"Points to remember|இவற்றை முயல்க|சிந்திக்க|செயல்பாடு|பயிற்சி|குறிப்பு|கற்றல் விளைவுகள்|நினைவில் கொள்க)")
FIGURE = re.compile(r"\b(?:Fig|figure|diagram|graph|table|shown|given below)\b|படம்|படத்தில்|வரைபடம்|அட்டவணை|கீழே", re.IGNORECASE)
MIN_Q, MAX_Q, MAX_A = 5, 60, 140
# Left-over figure labels or a damaged angle sign in the answer mean the page was read badly.
DAMAGED = re.compile(r"\bFig\.?\s*\d|படம்\s*\d|∠ = °")


def book_text(pages):
    """Cleaned page texts joined, with each character's page number kept alongside."""
    heads = running_heads(pages)
    text, owner = [], []
    for page in pages:
        if page["quality"] != "ok":
            continue
        clean = clean_page(page["text"], heads) + "\n"
        text.append(clean)
        owner += [page["page"]] * len(clean)
    return "".join(text), owner


def extract():
    books = config.load_books()
    rows = []
    for path in sorted(config.INTERIM.glob("*maths.jsonl")):
        pages = config.read_jsonl(path)
        book = books[pages[0]["book"]]
        chap = chapters.chapters(pages)
        text, owner = book_text(pages)
        starts = [m for m in HEAD.finditer(text)]
        for n, m in enumerate(starts):
            end = starts[n + 1].start() if n + 1 < len(starts) else len(text)
            body = text[m.end():end]
            stop = STOPS.search(body)
            body = body[:stop.start()] if stop else body
            sol = SOLUTION.search(body)
            if not sol:
                continue
            question = " ".join(body[:sol.start()].split())
            answer = "\n".join(line.strip() for line in body[sol.end():].splitlines() if line.strip())
            words_q, words_a = len(question.split()), len(answer.split())
            if not MIN_Q <= words_q <= MAX_Q or not 3 <= words_a <= MAX_A:
                continue
            if FIGURE.search(question) or DAMAGED.search(question + answer) or "\ufffd" in question + answer:
                continue
            if book["medium"] == "ta" and tamil_share(question) < 0.3:
                continue
            page = owner[m.start()]
            if chap.get(page) is None:
                continue
            rows.append({"id": f"ex-{book['id']}-{m[1].replace('.', '-')}-p{page}", "class": book["class"], "subject": "maths",
                         "medium": book["medium"], "chapter": chap[page], "type": "numeric",
                         "question": question, "answer": " ".join(answer.split()), "source_book": book["id"],
                         "page": page, "reviewed_by": "", "pattern": "worked-example",
                         "origin": "textbook worked example (question and solution as printed); not reviewed"})
    return rows
