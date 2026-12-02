"""Pull definition-style question-answer candidates out of the textbook text.

Patterns, not understanding: a sentence such as 'X are called Y.' becomes the question
'What are Y?' with the sentence as the answer. Every row is a candidate for a teacher to
accept, edit or reject (scripts/make_candidates.py writes the review sheet). The patterns
get some terms wrong, especially in Tamil, so nothing here counts as data until reviewed.
"""
import re

from . import chapters, config, engine, examples, textutil
from .extract import clean_page, running_heads

ANAPHORA_EN = ("therefore", "thus", "such ", "this ", "these ", "they ", "those ", "it ", "hence", "so ",
               "then ", "here ", "also ", "but ", "and ", "if ", "when ", "suppose", "let ")
ANAPHORA_TA = ("இவ்வாறு", "இவையே", "இந்த", "இவை", "இது ", "இதனால்", "இப்படிப்பட்ட", "மேலும்", "எனவே",
               "அவை", "அது ", "இங்கு", "இவ்", "அந்த")
PRONOUNS = {"its", "their", "his", "her", "our", "as", "it", "this", "that", "there", "these", "those", "he",
            "she", "they", "we", "you", "i", "which", "what"}
QUOTES = "‘’“”'\"()[]"
BULLET = "●•■❖·¾✓➢➔-  "
TAMIL_TERM = re.compile(r"[஀-௿ ]{3,}")
# One-word Tamil heads that are not a complete term on their own: keep the word before them.
GENERIC = {"எண்", "எண்கள்", "கோணம்", "கோணங்கள்", "கோடு", "கோடுகள்", "அளவு", "அளவுகள்", "பொருள்", "பொருள்கள்",
           "மாற்றம்", "வகை", "முறை", "அமைப்பு", "எண்ணாகும்"}
EN_CALLED = re.compile(r"^(?P<d>.+?),? (?:is|are) (?:also )?(?:called|known as|termed|named) (?P<t>[A-Za-z][A-Za-z\- ]{2,45})\.$")
EN_DEFINED = re.compile(r"^(?P<t>[A-Z][A-Za-z\- ]{2,40}?) (?:is|are) defined as .{12,}\.$")
EN_IS_A = re.compile(r"^(?P<t>[A-Z][A-Za-z\-]+(?: [A-Za-z\-]+){0,2}) (?:is|are) (?:a|an|the) .{25,}\.$")
TA_CALLED = re.compile(r"^(?P<d>.+?) (?P<t>[^\s.,;:]+(?: [^\s.,;:]+)?) (?:எனப்படும்|எனப்படுகிறது|எனப்படுகின்றன|என அழைக்கப்படும்|என்று அழைக்கப்படுகிறது|என அழைக்கப்படுகிறது)\.$")
TA_IS = re.compile(r"^(?P<t>[^\s.,;:]+(?: [^\s.,;:]+)?) என்பது .{12,} ஆகும்\.$")


def article_free(term):
    return re.sub(r"^(?:a|an|the) ", "", term.strip(QUOTES + " "), flags=re.IGNORECASE).strip()


def english(sentence):
    """(question, pattern) or None."""
    for name, rx in (("called", EN_CALLED), ("defined", EN_DEFINED), ("is-a", EN_IS_A)):
        m = rx.match(sentence)
        if not m:
            continue
        term = article_free(m["t"])
        if not term or term.split()[0].lower() in PRONOUNS or len(term.split()) > 4 or any(c.isdigit() for c in term):
            return None
        if name == "called" and term.lower() in sentence.lower()[:len(term) + 4]:
            return None
        plural = term.endswith("s") and not term.endswith(("ss", "us", "is", "ics"))
        shown = term if term.isupper() else term.lower()
        return f"What {'are' if plural else 'is'} {shown}?", name
    return None


def tamil_term(words):
    """Term from the last words of a 'called' sentence: the last word, plus the one before it when
    that one is a modifier (ends in a doubled consonant like இயற்கைக்) or the last word is generic."""
    words = [w.strip(QUOTES) for w in words]
    if len(words) == 2 and (words[0].endswith(("க்", "ப்", "ச்", "த்")) or words[1] in GENERIC):
        return " ".join(words)
    return words[-1]


def tamil(sentence):
    m = TA_CALLED.match(sentence)
    if m:
        term = tamil_term(m["t"].split())
        if TAMIL_TERM.fullmatch(term):
            return f"{term} என்றால் என்ன?", "called"
    m = TA_IS.match(sentence)
    if m:
        term = m["t"].strip(QUOTES)
        if TAMIL_TERM.fullmatch(term):
            return f"{term} என்றால் என்ன?", "is"
    return None


def usable(sentence, medium):
    n = len(sentence.split())
    if not 6 <= n <= 45 or sentence.endswith("?") or sum(c.isdigit() for c in sentence) > 6:
        return False
    if "�" in sentence or sentence[0].islower() and medium == "en":
        return False
    if medium == "en":
        return not sentence.lower().startswith(ANAPHORA_EN) and sum(ord(c) > 127 for c in sentence) <= 3
    return not sentence.startswith(ANAPHORA_TA) and textutil.tamil_share(sentence) > 0.8


def extract():
    books = config.load_books()
    rows, seen = [], set()
    for path in sorted(config.INTERIM.glob("*.jsonl")):
        pages = config.read_jsonl(path)
        heads, chap = running_heads(pages), chapters.chapters(pages)
        for page in pages:
            if page["quality"] != "ok" or chap[page["page"]] is None or engine.is_exercise(page["text"]):
                continue
            book = books[page["book"]]
            find = english if book["medium"] == "en" else tamil
            for n, sentence in enumerate(textutil.sentences(clean_page(page["text"], heads))):
                sentence = sentence.strip(BULLET)
                if not sentence or not usable(sentence, book["medium"]):
                    continue
                hit = find(sentence)
                if not hit:
                    continue
                question, pattern = hit
                key = (book["class"], book["subject"], book["medium"], question.lower())
                if key in seen:
                    continue
                seen.add(key)
                rows.append({"id": f"auto-{book['id']}-p{page['page']}-{n}", "class": book["class"],
                             "subject": book["subject"], "medium": book["medium"], "chapter": chap[page["page"]],
                             "type": "short" if len(sentence.split()) <= 25 else "explain",
                             "question": question, "answer": sentence, "source_book": book["id"],
                             "page": page["page"], "reviewed_by": "", "pattern": pattern,
                             "origin": "auto-extracted definition sentence; question made by pattern; not reviewed"})
    return rows + examples.extract()
