"""Make worked numeric problems (English and Tamil) whose answers are computed, not typed.

The answer is always calculated by the program, so it is right by construction; the wording
and the class level still need a teacher's look. Each row is tied to a textbook page that
teaches the topic (found by keyword), so the chapter-wise split works.
Run:  python scripts/make_numeric.py [--per-topic 12]
Writes data/qa/numeric_generated.jsonl
"""
import argparse
import csv
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bfutures import chapters, config


def fmt(x):
    return f"{x:.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else str(x)


def perimeter(r):
    a, b = r.randint(4, 40), r.randint(3, 30)
    v = 2 * (a + b)
    return (f"A rectangle is {a} cm long and {b} cm wide. Find its perimeter.",
            f"நீளம் {a} செ.மீ, அகலம் {b} செ.மீ உள்ள செவ்வகத்தின் சுற்றளவு காண்க.",
            f"Perimeter = 2 × (length + breadth) = 2 × ({a} + {b}) = {v} cm. Answer: {v}",
            f"சுற்றளவு = 2 × (நீளம் + அகலம்) = 2 × ({a} + {b}) = {v} செ.மீ. விடை: {v}")


def area(r):
    a, b = r.randint(4, 40), r.randint(3, 30)
    v = a * b
    return (f"Find the area of a rectangle of length {a} m and breadth {b} m.",
            f"நீளம் {a} மீ, அகலம் {b} மீ உள்ள செவ்வகத்தின் பரப்பளவு காண்க.",
            f"Area = length × breadth = {a} × {b} = {v} square metres. Answer: {v}",
            f"பரப்பளவு = நீளம் × அகலம் = {a} × {b} = {v} சதுர மீட்டர். விடை: {v}")


def triangle(r):
    b, h = 2 * r.randint(2, 20), r.randint(3, 25)
    v = b * h // 2
    return (f"Find the area of a triangle with base {b} cm and height {h} cm.",
            f"அடிப்பக்கம் {b} செ.மீ, உயரம் {h} செ.மீ உள்ள முக்கோணத்தின் பரப்பளவு காண்க.",
            f"Area = ½ × base × height = ½ × {b} × {h} = {v} square cm. Answer: {v}",
            f"பரப்பளவு = ½ × அடிப்பக்கம் × உயரம் = ½ × {b} × {h} = {v} சதுர செ.மீ. விடை: {v}")


def percent(r):
    p, n = r.choice([5, 10, 12, 15, 20, 25, 30, 40, 50, 60, 75]), 20 * r.randint(2, 40)
    v = n * p // 100
    return (f"Find {p}% of {n}.", f"{n}-இன் {p}% காண்க.",
            f"{p}% of {n} = {p}/100 × {n} = {v}. Answer: {v}",
            f"{n}-இன் {p}% = {p}/100 × {n} = {v}. விடை: {v}")


def interest(r):
    p, rate, t = 500 * r.randint(2, 40), r.choice([4, 5, 6, 8, 10, 12]), r.randint(1, 5)
    v = p * rate * t // 100
    return (f"Find the simple interest on ₹{p} at {rate}% per year for {t} years.",
            f"₹{p}-க்கு ஆண்டுக்கு {rate}% வட்டி வீதத்தில் {t} ஆண்டுகளுக்கான தனிவட்டி காண்க.",
            f"Simple interest = P × R × T / 100 = {p} × {rate} × {t} / 100 = ₹{v}. Answer: {v}",
            f"தனிவட்டி = அசல் × வட்டி வீதம் × காலம் / 100 = {p} × {rate} × {t} / 100 = ₹{v}. விடை: {v}")


def hcf(r):
    g = r.randint(2, 12)
    a, b = g * r.randint(2, 9), g * r.randint(2, 9)
    while a == b:
        b = g * r.randint(2, 9)
    v = math.gcd(a, b)
    return (f"Find the HCF of {a} and {b}.", f"{a}, {b} ஆகியவற்றின் மீ.பொ.வ காண்க.",
            f"The greatest number that divides both {a} and {b} is {v}. HCF = {v}. Answer: {v}",
            f"{a}, {b} இரண்டையும் வகுக்கும் மிகப்பெரிய எண் {v}. மீ.பொ.வ = {v}. விடை: {v}")


def lcm(r):
    a, b = r.randint(3, 15), r.randint(3, 15)
    v = a * b // math.gcd(a, b)
    return (f"Find the LCM of {a} and {b}.", f"{a}, {b} ஆகியவற்றின் மீ.சி.ம காண்க.",
            f"The smallest number that both {a} and {b} divide exactly is {v}. LCM = {v}. Answer: {v}",
            f"{a}, {b} இரண்டாலும் வகுபடும் மிகச்சிறிய எண் {v}. மீ.சி.ம = {v}. விடை: {v}")


def equation(r):
    x, a, b = r.randint(2, 15), r.randint(2, 9), r.randint(1, 20)
    c = a * x + b
    return (f"Solve the equation {a}x + {b} = {c}.", f"{a}x + {b} = {c} என்ற சமன்பாட்டைத் தீர்க்க.",
            f"{a}x = {c} − {b} = {c - b}, so x = {c - b} ÷ {a} = {x}. Answer: {x}",
            f"{a}x = {c} − {b} = {c - b}; எனவே x = {c - b} ÷ {a} = {x}. விடை: {x}")


def mean(r):
    xs = [r.randint(10, 60) for _ in range(5)]
    xs[-1] += (-sum(xs)) % 5
    v, s = sum(xs) // 5, ", ".join(map(str, xs))
    return (f"Find the mean of {s}.", f"{s} ஆகியவற்றின் சராசரி காண்க.",
            f"Sum = {sum(xs)}; mean = {sum(xs)} ÷ 5 = {v}. Answer: {v}",
            f"கூடுதல் = {sum(xs)}; சராசரி = {sum(xs)} ÷ 5 = {v}. விடை: {v}")


def speed(r):
    s, t = r.choice([20, 30, 40, 45, 50, 60, 72]), r.randint(2, 6)
    v = s * t
    return (f"A bus travels at {s} km per hour for {t} hours. How far does it go?",
            f"ஒரு பேருந்து மணிக்கு {s} கி.மீ வேகத்தில் {t} மணி நேரம் செல்கிறது. அது எவ்வளவு தொலைவு செல்லும்?",
            f"Distance = speed × time = {s} × {t} = {v} km. Answer: {v}",
            f"தொலைவு = வேகம் × காலம் = {s} × {t} = {v} கி.மீ. விடை: {v}")


def density(r):
    d, v = r.choice([2, 4, 5, 8, 10]), r.randint(3, 25)
    m = d * v
    return (f"A block has mass {m} g and volume {v} cm³. Find its density in g/cm³.",
            f"ஒரு கட்டியின் நிறை {m} கி, கன அளவு {v} செ.மீ³. அதன் அடர்த்தியை கி/செ.மீ³-ல் காண்க.",
            f"Density = mass ÷ volume = {m} ÷ {v} = {d} g/cm³. Answer: {d}",
            f"அடர்த்தி = நிறை ÷ கன அளவு = {m} ÷ {v} = {d} கி/செ.மீ³. விடை: {d}")


def convert(r):
    k = r.randint(2, 90)
    return (f"Convert {k} km into metres.", f"{k} கி.மீ-ஐ மீட்டராக மாற்றுக.",
            f"1 km = 1000 m, so {k} km = {k} × 1000 = {k * 1000} m. Answer: {k * 1000}",
            f"1 கி.மீ = 1000 மீ; எனவே {k} கி.மீ = {k} × 1000 = {k * 1000} மீ. விடை: {k * 1000}")


# topic: (generator, class, subject, English keyword, Tamil keyword)
TOPICS = [(perimeter, 6, "maths", "perimeter", "சுற்றளவு"), (area, 7, "maths", "area of a rectangle", "பரப்பளவு"),
          (triangle, 7, "maths", "area of a triangle", "முக்கோணத்தின் பரப்பளவு"),
          (percent, 7, "maths", "percentage", "சதவீதம்"), (interest, 8, "maths", "simple interest", "தனிவட்டி"),
          (hcf, 6, "maths", "HCF", "மீ.பொ.வ"), (lcm, 6, "maths", "LCM", "மீ.சி.ம"),
          (equation, 7, "maths", "equation", "சமன்பாடு"), (mean, 8, "maths", "mean", "சராசரி"),
          (speed, 7, "science", "speed", "வேகம்"), (density, 8, "science", "density", "அடர்த்தி"),
          (convert, 6, "science", "measurement", "அளவீட்டியல்")]


def find_page(books, cls, subject, medium, keyword):
    """First non-exercise page in a matching book that mentions the keyword: (book, page, chapter)."""
    for book in sorted((b for b in books.values() if b["class"] == cls and b["subject"] == subject and b["medium"] == medium), key=lambda b: b["id"]):
        path = config.INTERIM / f"{book['id']}.jsonl"
        if not path.exists():
            continue
        pages = config.read_jsonl(path)
        chap = chapters.chapters(pages)
        for page in pages:
            if page["page"] > 8 and keyword.lower() in page["text"].lower() and chap[page["page"]]:
                return book["id"], page["page"], chap[page["page"]]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-topic", type=int, default=12)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()
    books, rng, rows, skipped = config.load_books(), random.Random(args.seed), [], []
    for gen, cls, subject, en_key, ta_key in TOPICS:
        for medium, key, pick in (("en", en_key, (0, 2)), ("ta", ta_key, (1, 3))):
            where = find_page(books, cls, subject, medium, key)
            if not where:
                skipped.append(f"{gen.__name__}/{medium}")
                continue
            made, tries = set(), 0
            while len(made) < args.per_topic and tries < 200:
                tries += 1
                item = gen(rng)
                if item[pick[0]] in made:
                    continue
                made.add(item[pick[0]])
                rows.append({"id": f"num-{gen.__name__}-{medium}-{len(made):02d}", "class": cls, "subject": subject,
                             "medium": medium, "chapter": where[2], "type": "numeric", "question": item[pick[0]],
                             "answer": item[pick[1]], "source_book": where[0], "page": where[1], "reviewed_by": "",
                             "origin": "generated by scripts/make_numeric.py; answer computed; chapter is the first page using the topic word, so check it; wording not reviewed"})
    config.write_jsonl(config.QA / "numeric_generated.jsonl", rows)
    cols = ["id", "class", "subject", "medium", "chapter", "source_book", "page", "question", "answer",
            "status", "edited_question", "edited_answer", "edited_chapter", "reviewer"]
    with open(config.RESEARCH / "numeric_review.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} numeric rows written (review sheet: research/numeric_review.csv). Topics with no matching page (skipped): {skipped or 'none'}")


if __name__ == "__main__":
    main()
