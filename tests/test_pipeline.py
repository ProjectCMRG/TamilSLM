import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pymupdf
import pytest

from bfutures import (
    books,
    config,
    engine,
    evaluate,
    extract,
    llm,
    problems,
    qa,
    tamilpdf,
    textutil,
    tutor,
)
from bfutures.search import Index

LIGHT = ("Photosynthesis is the process by which green plants make food using sunlight, water "
         "and carbon dioxide. Oxygen is released during photosynthesis.")
TAMIL = ("ஒளிச்சேர்க்கை என்பது பசுந்தாவரங்கள் சூரிய ஒளி, நீர் மற்றும் கார்பன் டை ஆக்சைடைப் "
         "பயன்படுத்தி உணவு தயாரிக்கும் நிகழ்வு ஆகும்.")


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    for name, sub in [("RAW", "raw"), ("INTERIM", "interim"), ("PROCESSED", "processed"),
                      ("QA", "qa"), ("RESULTS", "results")]:
        monkeypatch.setattr(config, name, tmp_path / sub)
    monkeypatch.setattr(config, "CHUNKS", tmp_path / "processed" / "chunks.jsonl")
    return tmp_path


def chunk(book, page, text):
    b = config.load_books()[book]
    return {"id": f"{book}:p{page}:0", "book": book, "page": page, "class": b["class"],
            "subject": b["subject"], "medium": b["medium"], "text": text}


def corpus():
    return [chunk("c6-t1-en-science", 4, LIGHT),
            chunk("c6-t1-ta-science", 4, TAMIL),
            chunk("c6-t1-en-science", 9, "A magnet attracts iron, nickel and cobalt.")]


def test_book_manifest():
    all_books = config.load_books()
    assert len(all_books) == 28
    for medium in ("ta", "en"):
        for subject in ("maths", "science"):
            got = sorted((b["class"], b["term"]) for b in all_books.values()
                         if (b["medium"], b["subject"]) == (medium, subject))
            assert got == [(6, 1), (6, 2), (6, 3), (7, 1), (7, 2), (7, 3), (8, 0)]


@pytest.mark.parametrize("name,expected", [
    ("Class_6_Mathematics_English_Mathematics_-_Term_1_-_2025_Edition-www.tntextbooks.in.pdf",
     "c6-t1-en-maths"),
    ("7th_Science_Tamil Medium_Term III.pdf", "c7-t3-ta-science"),
    ("8th_Maths_EM_Text.pdf", "c8-all-en-maths"),
    ("c6-t2-ta-science.pdf", "c6-t2-ta-science"),
    ("7th_Social_Science_EM_Term 1.pdf", None),
    ("6th_Science_Term 1.pdf", None),       # medium unknown: must not guess
    ("6th_Maths_English.pdf", None),        # term unknown: must not guess
])
def test_guess_id(name, expected):
    assert books.guess_id(name, config.load_books()) == expected


def test_import_rejects_html_and_duplicates(workspace):
    fake = workspace / "saved.pdf"
    fake.write_text("<html>Sign in</html>")
    with pytest.raises(ValueError, match="not a PDF"):
        books.add(fake, "c6-t1-en-maths")
    real = workspace / "real.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_textbox((50, 50, 550, 750), LIGHT)
        doc.save(real)
    books.add(real, "c6-t1-en-science")
    with pytest.raises(ValueError, match="already imported"):
        books.add(real, "c6-t1-en-maths")


def test_pdf_to_chat(workspace, monkeypatch, capsys):
    source = workspace / "b.pdf"
    with pymupdf.open() as doc:
        doc.new_page().insert_textbox((50, 50, 550, 750), LIGHT)
        doc.new_page()
        doc.save(source)
    books.add(source, "c6-t1-en-science")
    report = extract.extract()
    assert (report[0]["ok"], report[0]["empty"]) == (1, 1)
    assert extract.build_chunks()
    lines = iter(["/class 6", "What is photosynthesis?", "/quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(lines))
    tutor.run()
    out = capsys.readouterr().out
    assert "green plants make food" in out and "c6-t1-en-science, PDF page 1" in out


def test_tamil_words_stay_whole():
    assert textutil.words("ஒளிச்சேர்க்கை என்றால் என்ன?") == ["ஒளிச்சேர்க்கை", "என்றால்", "என்ன"]


def test_tamil_quality_flags_garbled_text():
    assert extract.quality(TAMIL, "ta") == "ok"
    assert extract.quality("xspr;Nrh;f;if vd;gJ gRe;jhtuq;fs; #hpa xsp" * 2, "ta") == "suspect_encoding"
    broken = " ".join(["ெக ேத ைப"] * 10)  # vowel signs stored before consonants
    assert extract.quality(broken, "ta") == "suspect_encoding"


def test_search_and_refusal():
    index = Index(corpus())
    en = engine.answer(index, "What is photosynthesis?")
    assert en["found"] and en["sources"] == [{"book": "c6-t1-en-science", "page": 4}]
    ta = engine.answer(index, "ஒளிச்சேர்க்கையின் போது தாவரங்கள் என்ன செய்கின்றன?")
    assert ta["found"] and ta["sources"][0]["book"] == "c6-t1-ta-science"
    assert not engine.answer(index, "Who won the cricket world cup?")["found"]
    assert not engine.answer(index, "What is photosynthesis?", cls=8)["found"]


def row(i, chapter, medium="en"):
    return {"id": str(i), "class": 6, "subject": "science", "medium": medium, "chapter": chapter,
            "type": "short", "question": f"{'கேள்வி' if medium == 'ta' else 'Question'} {i}",
            "answer": "x", "source_book": f"c6-t1-{medium}-science"}


def test_split_has_no_chapter_leak_across_languages():
    rows, errors = qa.validate([row(f"{m}{c}{n}", c, m) for c in range(1, 11) for n in range(3)
                                for m in ("en", "ta")])
    assert not errors
    parts = qa.split(rows)
    groups = [{qa.group_of(r) for r in p} for p in parts.values()]
    assert all(groups) and not (groups[0] & groups[1] or groups[0] & groups[2] or groups[1] & groups[2])
    assert sum(map(len, parts.values())) == len(rows)


def test_validation_reports_bad_rows():
    bad = row(1, 1)
    bad["subject"] = "history"
    _, errors = qa.validate([bad, row(2, 1), row(2, 1)])
    assert len(errors) == 2 and "bad subject" in errors[0] and "duplicate" in errors[1]


def test_scoring():
    assert evaluate.correct({"type": "numeric", "answer": "Answer: 1,200"}, "so it is 1200")
    assert evaluate.correct({"type": "numeric", "answer": "0.5"}, "the answer is 1/2")
    assert evaluate.correct({"type": "numeric", "answer": "5"}, "6") is False
    assert evaluate.correct({"type": "explain", "answer": "x"}, "x") is None
    assert evaluate.char_f("நீர்", "நீர்") == 1.0 and evaluate.char_f("abc", "xyz") == 0.0


def test_ollama_client_and_eval(workspace, monkeypatch):
    seen = []

    class Fake(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            self.reply({"models": [{"name": "fake:latest"}]})

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.reply({"message": {"content": "The answer is 503"}})

        def reply(self, data):
            body = json.dumps(data).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(llm, "HOST", f"http://127.0.0.1:{server.server_port}")
    test = workspace / "test.jsonl"
    config.write_jsonl(test, [{"id": "1", "class": 6, "subject": "maths", "medium": "en",
                               "chapter": "1", "type": "numeric", "question": "125 + 378?",
                               "answer": "503"}])
    config.RESULTS.mkdir()
    summary = evaluate.run(test, "fake", rag=False)
    server.shutdown()
    server.server_close()
    assert summary["numeric_accuracy"] == 1.0 and seen[0]["model"] == "fake"


def test_problem_log_keeps_history(tmp_path, monkeypatch):
    monkeypatch.setattr(problems, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setattr(problems, "VIEW", tmp_path / "LOG.md")
    pid = problems.add("A problem", solution="first idea")
    problems.update(pid, solution="better idea", status="solved")
    text = (tmp_path / "LOG.md").read_text(encoding="utf-8")
    assert "better idea" in text and "solution was: first idea" in text and "solved" in text


def test_visual_order_is_restored():
    e, ee, ai, aa = "\u0bc6", "\u0bc7", "\u0bc8", "\u0bbe"
    assert tamilpdf.join_visual([e, "க", aa]) == "கொ"
    assert tamilpdf.join_visual([ee, "ம", aa, "ர\u0bcd"]) == "மோர\u0bcd"
    assert tamilpdf.join_visual([ai, "க", e, "ம", "ா"]) == "கைமொ"
    assert tamilpdf.join_visual([ee, "பி"]) == "பிே"  # nothing is dropped on odd input


def test_glyph_numbers_and_names():
    table = tamilpdf.GLYPHS
    assert (table[3], table[19], table[41], table[62], table[89]) == (" ", "0", "\u20b9", "க", "\u0bc6")
    assert (table[131], table[169], table[212], table[229]) == ("மி", "டு", "க\u0bcd", "ன\u0bcd")
    names = {"tm_ma_halant": "ம\u0bcd", "tm_nnna_halant": "ன\u0bcd", "tm_ka_halant": "க\u0bcd",
             "tm_m_ikaar": "மி", "tm_tt_ukaar": "டு", "tm_rr_uukaar": "றூ", "uni0B95": "க",
             "space": " ", "tm_unknown_ikaar": None, ".notdef": None}
    assert {n: tamilpdf.name_to_text(n) for n in names} == names


def test_quality_flags_doubled_signs():
    assert extract.quality("எடுத்துக்\u0bcd\u0bcdககாட்டு " * 5, "ta") == "suspect_encoding"


def test_import_searches_subfolders(workspace):
    source = workspace / "downloads" / "6th books"
    source.mkdir(parents=True)
    with pymupdf.open() as doc:
        doc.new_page().insert_textbox((50, 50, 550, 750), LIGHT)
        doc.save(source / "Class_6_Science_English_Term_1.pdf")
    books.import_folder(workspace / "downloads")
    assert (config.RAW / "c6-t1-en-science.pdf").exists()


def test_letters_without_a_pdf_mapping_are_recovered():
    assert "".join(tamilpdf.recover("ArialMT", g) for g in (48, 68, 87, 87, 72, 85)) == "Matter"
    assert tamilpdf.recover("SymbolMT", 8, "g117") == "\u00d7"
    assert tamilpdf.recover("Calibri", 415) == "ti"
    assert tamilpdf.recover("Wingdings-Regular", 1) == ""
    assert tamilpdf.recover("SomeOtherFont", 40) == "\ufffd"
    assert "\uf8eb\uf8ec\uf8ed".translate(tamilpdf.BRACKET_PIECES) == "("


def test_chunks_start_and_end_at_sentences_and_drop_page_heads():
    pages = [{"text": f"{n} Science\nPhotosynthesis\nPlants make food using light. It happens in leaves.\n{n}"}
             for n in range(1, 8)]
    heads = extract.running_heads(pages)
    clean = extract.clean_page(pages[2]["text"], heads)
    assert "Science" not in clean and "3" not in clean.split("\n")
    long_text = " ".join(f"Sentence number {i} says something about light." for i in range(60))
    chunks = list(extract.split_text(long_text))
    assert len(chunks) > 1
    assert all(c.startswith("Sentence") and c.endswith("light.") for c in chunks)
    assert chunks[1].startswith(chunks[0].rsplit(". ", 1)[-1])  # last sentence repeated


def test_answer_without_a_model_starts_at_a_sentence_and_skips_exercises():
    text = "Lightning is a big spark. It forms in clouds. Heat makes the air expand."
    assert engine.best_passage("then it rains. " + text, "How does lightning form?").startswith("Lightning is")
    assert engine.is_exercise("What is light? Why does it bend? Name two sources.")
    assert engine.is_exercise("1. Fill in the blanks. (i) Light travels in lines.")
    assert not engine.is_exercise(text)


def test_wrapped_tamil_lines_stay_in_one_sentence():
    # four long Tamil words on a wrapped line is normal text, not a heading
    text = "ஒளிச்சேர்க்கையின் பொழுது காற்றிலுள்ள கார்பன்\nடை ஆக்சைடும் மண்ணிலுள்ள நீரும் வினை புரிகின்றன.\nMixture\nA mixture has many parts."
    assert textutil.sentences(text) == ["ஒளிச்சேர்க்கையின் பொழுது காற்றிலுள்ள கார்பன் டை ஆக்சைடும் மண்ணிலுள்ள நீரும் வினை புரிகின்றன.",
                                        "Mixture", "A mixture has many parts."]
