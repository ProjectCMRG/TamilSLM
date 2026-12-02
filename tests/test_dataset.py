import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from apply_review import apply
from make_numeric import TOPICS

from bfutures import candidates
from bfutures.evaluate import last_number


def test_english_called():
    q, _ = candidates.english("Angles smaller than 90 degrees are called Acute angles.")
    assert q == "What are acute angles?"


def test_english_rejects_pronoun_and_anaphora():
    assert candidates.english("Its value is a number that depends on the situation here.") is None
    assert not candidates.usable("Therefore the sum of the angles is equal to 180 degrees.", "en")


def test_tamil_called():
    q, _ = candidates.tamil("வட்டப்பரிதியின் மீதுள்ள இரு புள்ளிகளை இணைக்கும் கோட்டுத்துண்டு நாண் எனப்படும்.")
    assert q == "நாண் என்றால் என்ன?"


def test_numeric_answers_end_with_the_computed_number():
    import random
    rng = random.Random(1)
    for gen, *_ in TOPICS:
        _, _, en_a, ta_a = gen(rng)
        assert last_number(en_a) == last_number(ta_a) is not None


def test_apply_review():
    pool = [{"id": "a", "question": "q", "answer": "x", "origin": "not reviewed"},
            {"id": "b", "question": "q2", "answer": "y", "origin": "not reviewed"}]
    sheet = [{"id": "a", "status": "edit", "edited_answer": "fixed", "reviewer": "Ms R"},
             {"id": "b", "status": "reject"}]
    out, counts = apply(sheet, pool)
    assert len(out) == 1 and out[0]["answer"] == "fixed" and out[0]["reviewed_by"] == "Ms R"
    assert counts["reject"] == 1


def test_question_fillers_do_not_count_as_coverage():
    from bfutures.search import Index
    idx = Index([{"id": "1", "text": "What is the name of the thing? It is the one.", "book": "b", "page": 1,
                  "class": 6, "subject": "maths", "medium": "en"}])
    assert idx.search("What is the capital of France?", k=1) == []


def test_review_can_fix_chapter():
    out, _ = apply([{"id": "a", "status": "edit", "edited_chapter": "4", "reviewer": "R"}],
                   [{"id": "a", "question": "q", "answer": "x", "chapter": "1", "origin": "not reviewed"}])
    assert out[0]["chapter"] == "4"


def test_answer_support():
    from bfutures.evaluate import support
    assert support("Prime numbers have two factors", "prime numbers have two factors") == 1.0
    assert support("unrelated words", "prime numbers have two factors") == 0.0


def test_worked_example_pairs_question_and_solution():
    import re

    from bfutures import examples
    text = "Example 2.1 Find the area of a rectangle 5 cm long and 3 cm wide.\nSolution\nArea = 5 × 3 = 15 sq. cm.\nExercise 2.1\n"
    m = examples.HEAD.search(text)
    body = text[m.end():]
    sol = examples.SOLUTION.search(body)
    assert m[1] == "2.1" and body[:sol.start()].startswith("Find the area")
    assert re.search(r"15", body[sol.end():])


def test_tamil_solution_heading_found():
    from bfutures import examples
    assert examples.SOLUTION.search("தீர்வு\nx = 5")


def test_review_decide_and_save(tmp_path):
    from bfutures import reviewer
    row = {c: "" for c in reviewer.COLUMNS} | {"id": "a", "question": "q", "answer": "x"}
    assert reviewer.decide(row, "accept", "q", "x", "Me") == "accept"
    assert reviewer.decide(row, "accept", "q", "fixed", "Me") == "edit" and row["edited_answer"] == "fixed"
    path = tmp_path / "s.csv"
    reviewer.save(path, [row])
    assert reviewer.load([path])[0][1][0]["status"] == "edit"


def test_review_warnings_and_sampling():
    from bfutures import reviewer
    base = {c: "" for c in reviewer.COLUMNS} | {"pattern": "called", "medium": "en", "question": "What is a cell?",
                                                "answer": "Therefore it is small.", "class": "6", "subject": "science"}
    assert len(reviewer.warnings(base)) == 2
    rows = [base | {"id": str(n)} for n in range(10)]
    sheets = [(None, rows)]
    assert len(reviewer.todo(sheets, sample=4)) == 4
    rows[0]["status"] = "accept"
    assert (0, 0) not in reviewer.todo(sheets)


def test_answer_site_link_parsing():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    from fetch_answers import chapter_links
    html = ('<a href="https://samacheerguru.com/samacheer-kalvi-6th-science-term-1-chapter-2/">x</a>'
            '<a href="https://samacheerkalviguru.com/samacheer-kalvi-6th-science-guide-term-3-chapter-6-in-tamil/">y</a>'
            '<a href="https://samacheerguru.com/samacheer-kalvi-7th-science-term-1-chapter-2/">other class</a>'
            '<a href="https://example.com/samacheer-kalvi-6th-science-term-1-chapter-2/">other host</a>')
    assert chapter_links(html, 6, "science") == {
        "https://samacheerguru.com/samacheer-kalvi-6th-science-term-1-chapter-2/": (1, 2, "en"),
        "https://samacheerkalviguru.com/samacheer-kalvi-6th-science-guide-term-3-chapter-6-in-tamil/": (3, 6, "ta")}


SAMPLE_PAGE = """Question 1.
Which gas do plants take in?
(a) Oxygen
(b) Carbon dioxide
Answer:
(b) Carbon dioxide
II. True or false.
1. The sun is a star.
2. The moon makes its own light.
Answer:
1. True
2. False
IV. Analogy
Bird: Fly, Fish?
Answer:
Swim
"""


def test_copied_answer_page_is_parsed():
    from bfutures import answers
    rows = answers.parse("Samacheer Kalvi 6th Science X Text Book Back Questions and Answers\nI. Choose the correct answer\n" + SAMPLE_PAGE)
    by = {(r[1], r[3]): r for r in rows}
    assert by[("I", 1)][4].startswith("Which gas") and by[("I", 1)][5] == "(b) Carbon dioxide" and by[("I", 1)][6] == "mcq"
    assert by[("II", 2)][4] == "True or false: The moon makes its own light." and by[("II", 2)][5] == "False"
    assert by[("IV", 1)][5] == "Swim"


def test_chapter_numbers_are_smoothed():
    from bfutures.answers import smooth
    found = {1: None, 2: None, 3: 1, 4: 1, 5: 0, 6: 43, 7: 2, 8: None, 9: 3}
    assert smooth(found, list(range(1, 10))) == {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 2, 8: 2, 9: 3}


def test_tamil_copied_page_is_parsed():
    from bfutures import answers
    text = ("6th Science Guide X Text Book Back Questions and Answers\nII. சரியா தவறா என எழுதுக.\n\nQuestion 1.\n"
            "சூரியன் ஒரு விண்மீன்.\nவிடை:\nசரி\n\nSamacheer Kalvi 6th Science Guide Term 1 Chapter 1 X\n\n"
            "Question 2.\nசந்திரன் தானாக ஒளிரும்.\nவிடை:\n")
    rows = answers.parse(text)
    assert len(rows) == 1 and rows[0][5] == "சரி"  # the question with no answer is skipped


def test_answer_continuation_lines_and_math_letters():
    from bfutures import answers
    text = ("X Text Book Back Questions and Answers\nII. Correct the wrong ones.\n\n1. One is right\n2. Two is wrong\n\n"
            "Answer:\n\n1. correct\n2. wrong.\nTwo is really three.\n")
    rows = answers.parse(text)
    assert rows[1][5] == "wrong. Two is really three."
    assert answers.plain("𝑑⁢𝑖⁢𝑠⁢𝑡") == "dist"
