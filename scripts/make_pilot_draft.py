"""Build data/qa/pilot_draft.jsonl: 48 draft question-answer rows (24 English, 24 Tamil).

Concept answers are copied word for word from the cited textbook page (checked below).
Numeric questions are written by hand and the answers are computed. Nothing here has been
reviewed by a teacher, so it is for testing the pipeline, not for reporting results.
Needs data/interim from `bf.py extract`. Usage: python scripts/make_pilot_draft.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bfutures import config

PAGES = {}
def page(book, n):
    if book not in PAGES:
        PAGES[book] = {p["page"]: " ".join(p["text"].split()) for p in config.read_jsonl(config.INTERIM / f"{book}.jsonl")}
    return PAGES[book][n]

def span(book, n, start):
    t = page(book, n)
    m = re.search(start, t)
    if not m:
        raise SystemExit(f"NOT FOUND {book} p{n}: {start}")
    end = re.search(r"[.?!](?=\s|$)", t[m.start() + 12:])
    return t[m.start(): m.start() + 12 + end.end()] if end else t[m.start():]

# (key, class, subject, chapter, type, {lang: (book, page, question, [start patterns])})
CONCEPT = [
 ("m01", 6, "maths", 1, "short", {"en": ("c6-t2-en-maths", 11, "What is a composite number?", [r"A natural number having more than 2 factors", r"For example, 15 is a composite"]),
                                  "ta": ("c6-t2-ta-maths", 9, "பகு எண் என்றால் என்ன?", [r"ஓர் இயல் எண்ணானது இரண்டிற்கும் மேற்பட்ட"])}),
 ("m02", 6, "maths", 1, "short", {"en": ("c6-t2-en-maths", 13, "What are twin primes?", [r"A pair of prime numbers whose difference", r"For example, \(5, 7\)"]),
                                  "ta": ("c6-t2-ta-maths", 11, "இரட்டைப் பகா எண்கள் என்றால் என்ன?", [r"ஒரு சோடி பகா எண்களின் வேறுபாடு", r"எடுத்துக்காட்டாக \(5, 7\)"])}),
 ("m03", 6, "maths", 3, "short", {"en": ("c6-t3-en-maths", 44, "How do you find the perimeter of a square?", [r"Perimeter of a square = Total"]),
                                  "ta": ("c6-t3-ta-maths", 50, "சதுரத்தின் சுற்றளவை எவ்வாறு காண்பது?", [r"சதுரத்தின் சுற்றளவு = சதுரத்தின் மொத்த"])}),
 ("m04", 8, "maths", 5, "short", {"en": ("c8-all-en-maths", 173, "State the Pythagoras theorem.", [r"In a right angled triangle, the square of the hypotenuse"]),
                                  "ta": ("c8-all-ta-maths", 180, "பிதாகரஸ் தேற்றத்தைக் கூறுக.", [r"ஒரு செங்கோண முக்கோணத்தில் கர்ணத்தின் வர்க்கம்"])}),
 ("m05", 8, "maths", 3, "short", {"en": ("c8-all-en-maths", 104, "What is a linear equation in one variable?", [r"Therefore, an equation containing only one variable"]),
                                  "ta": ("c8-all-ta-maths", 107, "ஒரு மாறியில் அமைந்த நேரியல் சமன்பாடு என்றால் என்ன?", [r"அதாவது, ஒரு சமன்பாடு ஒரே ஒரு மாறியில்"])}),
 ("m06", 6, "maths", 1, "short", {"en": ("c6-t2-en-maths", 24, "How does the LCM of numbers compare with the largest of the given numbers?", [r"LCM is always greater than or equal to"]),
                                  "ta": ("c6-t2-ta-maths", 23, "கொடுக்கப்பட்ட எண்களில் பெரிய எண்ணுடன் மீ.சி.ம-வை ஒப்பிடுக.", [r"மீ.சி.ம ஆனது எப்பொழுதும் கொடுக்கப்பட்ட"])}),
 ("m07", 7, "maths", 2, "short", {"en": ("c7-t2-en-maths", 44, "What is the area of a circle?", [r"Area of the circle is the region enclosed"]),
                                  "ta": ("c7-t2-ta-maths", 48, "வட்டத்தின் பரப்பளவு என்றால் என்ன?", [r"ஒரு வட்டத்திற்குள் அடைபடும் பகுதி"])}),
 ("s01", 6, "science", 3, "short", {"en": ("c6-t1-en-science", 47, "What is a mixture?", [r"A mixture is an impure substance"]),
                                    "ta": ("c6-t1-ta-science", 47, "கலவை என்றால் என்ன?", [r"ஒரு கலவை என்பது ஒன்றுக்கு மேற்பட்ட"])}),
 ("s02", 8, "science", 7, "short", {"en": ("c8-all-en-science", 76, "What are natural magnets?", [r"Magnets found in the nature"]),
                                    "ta": ("c8-all-ta-science", 78, "இயற்கைக் காந்தங்கள் என்றால் என்ன?", [r"இயற்கையிலேயே கிடைக்கும் காந்தங்களே"])}),
 ("s03", 8, "science", 14, "short", {"en": ("c8-all-en-science", 160, "What do acids release when they dissolve in water?", [r"Thus, acids are defined as"]),
                                     "ta": ("c8-all-ta-science", 168, "அமிலங்கள் நீரில் கரையும்போது என்ன தருகின்றன?", [r"அமிலங்கள் நீரில் கரைந்து ஹைட்ரஜன் அயனிகளைத்"])}),
 ("s04", 7, "science", 2, "short", {"en": ("c7-t1-en-science", 20, "What is the unit of speed?", [r"The unit of speed is"]),
                                    "ta": ("c7-t1-ta-science", 21, "வேகத்தின் அலகு என்ன?", [r"வேகம் = தொலைவு / காலம்"])}),
 ("s05", 6, "science", 3, "short", {"en": ("c6-t2-en-science", 42, "What are chemical changes?", [r"Chemical changes are the permanent changes"]),
                                    "ta": ("c6-t2-ta-science", 44, "வேதியியல் மாற்றங்கள் என்றால் என்ன?", [r"வேதியியல் மாற்றங்கள் புதிய பொருள்களை"])}),
 ("s06", 7, "science", 1, "short", {"en": ("c7-t1-en-science", 11, "Define density.", [r"Density of a substance is defined as"]),
                                    "ta": ("c7-t1-ta-science", 12, "அடர்த்தியை வரையறு.", [r"ஒரு பொருளின் அடர்த்தி என்பது"])}),
 ("s07", 7, "science", 4, "short", {"en": ("c7-t2-en-science", 64, "What is an organ?", [r"A collection of different tissues worked together"]),
                                    "ta": ("c7-t2-ta-science", 75, "உறுப்பு என்றால் என்ன?", [r"வெவ்வேறு திசுக்களின் தொகுப்பானது"])}),
 ("s08", 6, "science", 4, "short", {"en": ("c6-t2-en-science", 56, "What happens during photosynthesis?", [r"During photosynthesis, carbon"]),
                                    "ta": ("c6-t2-ta-science", 60, "ஒளிச்சேர்க்கையின் பொழுது என்ன நிகழ்கிறது?", [r"ஒளிச்சேர்க்கையின் பொழுது, காற்றிலுள்ள"])}),
 ("s09", 8, "science", 5, "short", {"en": ("c8-all-en-science", 55, "What causes the lightning that we see?", [r"This discharge produces lot of heat"]),
                                    "ta": ("c8-all-ta-science", 58, "நாம் காணும் மின்னல் எதனால் தோன்றுகிறது?", [r"இந்த மின்னிறக்கம் காரணமாக"])}),
]

def num(x):
    return f"{x:g}"
NUMERIC = [
 ("n01", 6, "maths", 3, ("c6-t3-en-maths", 44), ("c6-t3-ta-maths", 50),
  "The side of a square is 9 cm. Find its perimeter.", "சதுரத்தின் ஒரு பக்கம் 9 செ.மீ எனில் அதன் சுற்றளவைக் காண்க.",
  lambda: 4*9, "Perimeter = 4 × side = 4 × 9 = {a} cm. The answer is {a}.", "சுற்றளவு = 4 × பக்கம் = 4 × 9 = {a} செ.மீ. விடை {a}."),
 ("n02", 6, "maths", 3, ("c6-t3-en-maths", 43), ("c6-t3-ta-maths", 49),
  "The length of a rectangle is 15 cm and its breadth is 8 cm. Find its perimeter.", "ஒரு செவ்வகத்தின் நீளம் 15 செ.மீ மற்றும் அகலம் 8 செ.மீ எனில் அதன் சுற்றளவைக் காண்க.",
  lambda: 2*(15+8), "Perimeter = 2 (l + b) = 2 (15 + 8) = {a} cm. The answer is {a}.", "சுற்றளவு = 2 (l + b) = 2 (15 + 8) = {a} செ.மீ. விடை {a}."),
 ("n03", 8, "maths", 5, ("c8-all-en-maths", 173), ("c8-all-ta-maths", 180),
  "The two shorter sides of a right angled triangle are 6 cm and 8 cm. Find the hypotenuse.", "ஒரு செங்கோண முக்கோணத்தின் இரண்டு சிறிய பக்கங்கள் 6 செ.மீ மற்றும் 8 செ.மீ எனில் கர்ணத்தின் நீளம் காண்க.",
  lambda: (6**2+8**2)**0.5, "Hypotenuse² = 6² + 8² = 36 + 64 = 100, so the hypotenuse is {a} cm. The answer is {a}.", "கர்ணம்² = 6² + 8² = 36 + 64 = 100, எனவே கர்ணம் {a} செ.மீ. விடை {a}."),
 ("n04", 7, "maths", 2, ("c7-t2-en-maths", 44), ("c7-t2-ta-maths", 48),
  "Find the area of a circle of radius 7 cm. (Use π = 22/7)", "ஆரம் 7 செ.மீ உள்ள வட்டத்தின் பரப்பளவைக் காண்க. (π = 22/7 என்க)",
  lambda: 22/7*7*7, "Area = πr² = 22/7 × 7 × 7 = {a} sq. cm. The answer is {a}.", "பரப்பளவு = πr² = 22/7 × 7 × 7 = {a} ச.செ.மீ. விடை {a}."),
 ("n05", 6, "maths", 1, ("c6-t2-en-maths", 22), ("c6-t2-ta-maths", 22),
  "Find the LCM of 12 and 18.", "12 மற்றும் 18 ஆகிய எண்களின் மீ.சி.ம காண்க.",
  lambda: 36, "12 = 2 × 2 × 3 and 18 = 2 × 3 × 3, so LCM = 2 × 2 × 3 × 3 = {a}. The answer is {a}.", "12 = 2 × 2 × 3 மற்றும் 18 = 2 × 3 × 3, எனவே மீ.சி.ம = 2 × 2 × 3 × 3 = {a}. விடை {a}."),
 ("n06", 6, "maths", 1, ("c6-t2-en-maths", 25), ("c6-t2-ta-maths", 26),
  "The HCF of two numbers is 4 and their LCM is 48. If one number is 16, find the other number.", "இரண்டு எண்களின் மீ.பெ.கா 4 மற்றும் மீ.சி.ம 48. ஒரு எண் 16 எனில் மற்றொரு எண்ணைக் காண்க.",
  lambda: 4*48/16, "Product of two numbers = HCF × LCM = 4 × 48 = 192, so the other number = 192 ÷ 16 = {a}. The answer is {a}.", "இரு எண்களின் பெருக்கற்பலன் = மீ.பெ.கா × மீ.சி.ம = 4 × 48 = 192, எனவே மற்றொரு எண் = 192 ÷ 16 = {a}. விடை {a}."),
 ("n07", 7, "maths", 2, ("c7-t3-en-maths", 42), ("c7-t3-ta-maths", 41),
  "The price of a shirt decreased from ₹100 to ₹80. Find the percentage of decrease.", "ஒரு சட்டையின் விலை ₹100 இலிருந்து ₹80 ஆகக் குறைந்தது. குறைந்த சதவீதத்தைக் காண்க.",
  lambda: (100-80)/100*100, "Percentage of decrease = (100 − 80) ÷ 100 × 100 = {a}%. The answer is {a}.", "குறைந்த சதவீதம் = (100 − 80) ÷ 100 × 100 = {a}%. விடை {a}."),
 ("n08", 8, "maths", 3, ("c8-all-en-maths", 104), ("c8-all-ta-maths", 107),
  "Solve the equation 3x + 5 = 20.", "3x + 5 = 20 என்ற சமன்பாட்டைத் தீர்க்க.",
  lambda: (20-5)/3, "3x = 20 − 5 = 15, so x = 15 ÷ 3 = {a}. The answer is {a}.", "3x = 20 − 5 = 15, எனவே x = 15 ÷ 3 = {a}. விடை {a}."),
]

NOTE = "Draft by Claude on 2026-12-02. Answer copied from the textbook page; not yet reviewed by a teacher."
NOTE_NUM = "Draft by Claude on 2026-12-02. Question written by hand, answer computed; concept is on the cited page. Not yet reviewed by a teacher."
rows = []
for key, cls, subj, ch, typ, langs in CONCEPT:
    for lang, (book, pg, q, starts) in langs.items():
        a = " ".join(span(book, pg, s) for s in starts).split(" ● ")[0]
        assert " ".join(a.split()) in page(book, pg), f"answer is not on the cited page: {key} {lang}"
        rows.append({"id": f"pilot-{key}-{lang}", "class": cls, "subject": subj, "medium": lang, "chapter": ch, "type": typ,
                     "question": q, "answer": a, "source_book": book, "page": pg, "reviewed_by": "", "origin": NOTE})
for key, cls, subj, ch, en_src, ta_src, qe, qt, fn, ae, at in NUMERIC:
    a = fn()
    assert abs(a - round(a)) < 1e-9, (key, a)
    a = num(round(a))
    for lang, (book, pg), q, ans in (("en", en_src, qe, ae), ("ta", ta_src, qt, at)):
        rows.append({"id": f"pilot-{key}-{lang}", "class": cls, "subject": subj, "medium": lang, "chapter": ch, "type": "numeric",
                     "question": q, "answer": ans.format(a=a), "source_book": book, "page": pg, "reviewed_by": "", "origin": NOTE_NUM})
out = ROOT / "data" / "qa" / "pilot_draft.jsonl"
with open(out, "w", encoding="utf-8") as f:
    f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
print(len(rows), "rows")
for r in rows:
    if r["type"] != "numeric":
        print(f"{r['id']} [{r['source_book']} p{r['page']}] Q: {r['question']}\n    A: {r['answer'][:330]}")
