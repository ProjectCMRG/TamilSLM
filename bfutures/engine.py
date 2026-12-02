"""The tutor logic. The terminal, web and mobile front ends should all call this."""
import re

from . import llm
from .textutil import language, sentences, terms

EXERCISE_PENALTY = 0.6  # untuned; compare 1.0 (off) and others on the validation set
EXERCISE_POOL = 12
MIN_COVERAGE = 0.45  # set from pilot questions (lowest in-scope coverage 0.47); see P-017

SYSTEM = ("You are a patient Maths and Science tutor for Tamil Nadu students in classes 6 to 8. "
          "Use only the textbook passages given. If they do not contain the answer, say so. "
          "Explain in simple words, show steps for sums, and reply in {language}.")
NOT_FOUND = {"en": "I could not find this in the textbooks I have. Please ask your teacher.",
             "ta": "இது என்னிடம் உள்ள பாடப்புத்தகங்களில் கிடைக்கவில்லை. உங்கள் ஆசிரியரிடம் கேளுங்கள்."}
NAMES = {"en": "English", "ta": "Tamil"}


def messages(question, passages, lang):
    context = "\n\n".join(f"[{i}] {p}" for i, p in enumerate(passages, 1)) or "(none)"
    return [{"role": "system", "content": SYSTEM.format(language=NAMES[lang])},
            {"role": "user", "content": f"Textbook passages:\n{context}\n\nQuestion: {question}"}]


def best_passage(text, question, low=40, high=90):
    """Without a model: start at the sentence that matches the question best and read on
    until there are enough words, so the answer begins at a sentence, not mid-way."""
    parts = sentences(text)
    wanted = set(terms(question))
    if not parts or not wanted:
        return text
    scores = [len(wanted & set(terms(p))) for p in parts]
    first = scores.index(max(scores))
    # a passage that opens in lower case continues a sentence from the previous page
    while first + 1 < len(parts) and parts[first][:1].islower() and parts[first][:1].isascii():
        first += 1
    out, count = [], 0
    for part in parts[first:]:
        n = len(part.split())
        if out and count + n > high:
            break
        out.append(part)
        count += n
        if count >= low:
            break
    return " ".join(out)


LIST_MARK = re.compile(r"(?:^|\s)(?:\d{1,2}\.|\([ivx]{1,4}\)|\([a-d]\))\s")
EXERCISE_WORDS = ("Exercise", "Fill in the blanks", "True or False", "Choose the correct", "Match the following",
                  "சரியா அல்லது தவறா", "கோடிட்ட இடங்களை", "சரியான விடையைத் தேர்ந்தெடு", "பொருத்துக", "பயிற்சி")


def is_exercise(text):
    """Exercise lists give tasks rather than explain, but they match a question's words well:
    many questions, many numbered items, or a stock exercise phrase."""
    parts = sentences(text)
    if not parts:
        return False
    if sum(p.endswith("?") for p in parts) / len(parts) >= 0.3:
        return True
    return len(LIST_MARK.findall(text)) * 25 >= len(text.split()) or any(w in text for w in EXERCISE_WORDS)


def answer(index, question, model=None, cls=None, subject=None, medium=None, lang=None, rag=True):
    lang = lang or language(question)
    hits = []
    if rag:
        hits = index.search(question, k=EXERCISE_POOL, **{"class": cls, "subject": subject,
                                                          "medium": medium or lang})
        # Exercise lists repeat the question's words but explain nothing: rank them lower (P-020).
        hits = sorted(hits, key=lambda h: -h[0] * (EXERCISE_PENALTY if is_exercise(h[2]["text"]) else 1))[:6]
        if not hits or hits[0][1] < MIN_COVERAGE:
            return {"answer": NOT_FOUND[lang], "sources": [], "found": False}
    sources = [{"book": c["book"], "page": c["page"]} for _, _, c in hits[:3]]
    if model:
        text, _ = llm.chat(model, messages(question, [c["text"] for _, _, c in hits[:3]], lang))
    elif hits:
        # no model: best sentences of the best passage that is not an exercise list
        top = next((h for h in hits if not is_exercise(h[2]["text"])), hits[0])
        text = best_passage(top[2]["text"], question)
        sources = [{"book": top[2]["book"], "page": top[2]["page"]}]
    else:
        raise ValueError("a model is required when retrieval is off")
    return {"answer": text, "sources": sources, "found": True}
