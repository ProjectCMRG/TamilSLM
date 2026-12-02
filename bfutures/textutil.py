"""Tamil and English text handling.

Python's \\w does not match Tamil vowel signs or the pulli, so it breaks Tamil
words into fragments (problem P-004). Tamil is matched by Unicode block instead.
"""
import re
import unicodedata

TAMIL = r"\u0b80-\u0bff"
TOKEN = re.compile(rf"[{TAMIL}]+|[a-z]+|\d+(?:\.\d+)?")
STOP = set("""a an the is are was were be of to in on and or for what why how when which who
define explain give write does do did during with by from it its this that me about called
என்ன என்றால் ஏன் எப்படி எது எவை யார் எப்போது ஒரு மற்றும் அல்லது பற்றி விளக்குக
விளக்கு வரையறு கூறு எழுதுக என்பது யாது
போது போன்ற உள்ள ஆகும் செய்கிறது செய்கின்றன செய்கிறார்""".split())


def normalise(text):
    text = unicodedata.normalize("NFC", text)
    return text.replace("\u200b", "").replace("\u200c", "").replace("\u200d", "")


def words(text):
    return TOKEN.findall(normalise(text).lower())


def terms(text, ngram=4):
    """Search terms: words, plus character n-grams for long Tamil words so that
    suffixed forms can still match. ngram=0 switches n-grams off (for ablation)."""
    out = []
    for w in words(text):
        if w in STOP:
            continue
        if w.isascii() and len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
        if ngram and "\u0b80" <= w[0] <= "\u0bff" and len(w) > ngram:
            out.extend("#" + w[i:i + ngram] for i in range(len(w) - ngram + 1))
    return out


SENTENCE_END = re.compile(r"(?<=[.?!])\s+(?=[\u0b80-\u0bffA-Z0-9\u201c\u2018(\[])")


def sentences(text):
    """Split page text into sentences. A very short line (30 characters or fewer) with no end
    punctuation is a heading or label and is kept apart from the line after it; other line
    breaks are just wrapping. Counted in characters, because Tamil words are long and a
    wrapped Tamil line often has only four or five words."""
    parts, current = [], []
    for line in text.split("\n"):
        line = line.strip()
        if not line:
            continue
        current.append(line)
        if line[-1] in ".?!:" or len(line) <= 30:
            parts.append(" ".join(current))
            current = []
    if current:
        parts.append(" ".join(current))
    return [s.strip() for part in parts for s in SENTENCE_END.split(part) if s.strip()]


def tamil_share(text):
    """Share of letters (and Tamil signs) that are in the Tamil block."""
    ta = sum("\u0b80" <= ch <= "\u0bff" for ch in text)
    other = sum(ch.isalpha() and not "\u0b80" <= ch <= "\u0bff" for ch in text)
    return ta / (ta + other) if ta + other else 0.0


def language(text):
    return "ta" if tamil_share(text) > 0.3 else "en"
