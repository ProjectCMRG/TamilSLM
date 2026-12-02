# Building Futures

Nurturing Maths and Science skills of Tamil Nadu rural middle school children through a Tamil small language model.
Classes 6 to 8, Samacheer Kalvi, Tamil and English medium. Offline first.

## Status on 2026-12-02

| Part | State |
|---|---|
| Textbooks | All 28 PDFs and 28 EPUBs downloaded (`research/textbook_inventory.csv`). The Class 7 Term 2 Tamil Maths EPUB is a duplicate of Term 3 and must be downloaded again |
| Text extraction | Run on all 28 real books: 3,829 of 3,905 pages pass the automatic check (Tamil 1,955 of 2,008, English 1,874 of 1,897). Tamil text is decoded from glyphs because the PDF text layer is garbled. Accuracy has not been checked by a human yet (`scripts/make_review_pack.py`) |
| Search | 8,739 passages, builds in about a second. In-scope questions find on-topic passages; out-of-scope questions are **not** refused yet (problem P-017) |
| Terminal tutor | Runs; shows textbook passages without a model, or uses a local Ollama model. Answers now start at sentence boundaries (P-019). Run `tutor_window.bat` (window, shows Tamil correctly) or `chat_windows.bat` (terminal; Tamil looks broken there) |
| Question set | 48 draft rows (24 English, 24 Tamil, unreviewed) in `data/qa/pilot_draft.jsonl`, see `research/pilot_set.md`. Search-only baseline: retrieval hit 0.54 |
| Training | Script checked on a tiny random model only; no real model trained. GPU steps: `docs/GPU_RUN_SHEET.md` |
| Model comparison | Plan and candidate list ready; no results |
| Web and mobile app | Later phases |

See `research/PROBLEM_LOG.md` for every problem found so far.

## Start here (Windows, PowerShell, inside this folder)

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest
# put the downloaded PDFs (subfolders are fine) in textbooks\, then:
.venv\Scripts\python bf.py books import textbooks
.venv\Scripts\python bf.py extract
.venv\Scripts\python bf.py index
.venv\Scripts\python bf.py chat --class 6
```

On Ubuntu use `python3 -m venv .venv` and `.venv/bin/python`.

## Building a dataset from the textbooks (no datasets yet)

```
python scripts/make_candidates.py     # definition-style Q&A from the books -> research/candidate_review.csv (300 rows)
python scripts/make_numeric.py        # computed maths/science problems, English and Tamil -> data/qa/numeric_generated.jsonl
python scripts/apply_review.py research/candidate_review.csv   # accepted/edited rows -> data/qa/reviewed.jsonl
python bf.py qa data/qa/reviewed.jsonl
```

`python scripts/make_review_sheets.py --done research/candidate_review_completed.csv` writes one sheet per book (`research/review_by_book/<book>.csv`) with definition questions, textbook worked examples (maths) and calculated problems; `apply_review.py` accepts several sheets at once.

**Review it yourself in a window:** double-click `review_windows.bat` (or run it with options, for example `review_windows.bat --reviewer "Your Name" --sample 75`). It shows the question, the answer and the textbook page side by side, with the answer highlighted on the page. F1 accept, F2 save your edit (change the text in the boxes first), F3 reject, F4 skip, F5 undo. It saves to the sheet after every key press, so you can stop any time. `--book c6-t1-en-maths` reviews one book; `--pattern worked-example` one kind of row. `--sample N` picks a fixed random N rows per class, subject and medium, so you can review a sample first and measure how often rows pass.

**Answers copied by hand (private study copy):** open a chapter answers page, Ctrl+A, Ctrl+C, paste into Notepad, save as UTF-8 in `data/raw/answers/` named like `c6-t1-en-science-ch1.txt` (class, term, medium, subject, chapter). Items that are pictures (match the following, tables) can be typed into a second file ending `-images.txt`. Then run `python scripts/make_review_sheets.py --done research/candidate_review_completed.csv`: the questions and answers appear in that book's review sheet (pattern `book-back`) and in `data/qa/answers_site.jsonl`. Review them in the review window like the other rows.

**Automatic download (did not work on the user's PC so far):** double-click `fetch_answers_windows.bat`. It reads the class 6-8 maths and science index pages on samacheerguru.com, then saves each chapter answer page (English on samacheerguru.com, Tamil on samacheerkalviguru.com) to `data/raw/answers/`. It obeys robots.txt, waits 3 seconds between pages and can be stopped and re-run. These pages are other people's work: keep them private and cite the source.

A teacher fills `status` (accept, edit, reject) in the review sheet. Only reviewed rows should be used for training or reported results. The sheet is gitignored (it holds textbook text).

## Your datasets

Provide CSV or JSONL with these columns (see `data/qa/format_example.jsonl`):

`id, class, subject (maths|science), medium (ta|en|bi), chapter, type (explain|short|numeric|mcq), question, answer`
and, strongly recommended, `source_book` (book ID), `page` (PDF page number), `reviewed_by`, `origin`.

```
python bf.py qa data/qa/your_file.csv        # validates, then writes data/qa/splits/
python bf.py eval data/qa/splits/val.jsonl   # search-only baseline
```

## Map

| Path | Contents |
|---|---|
| `bf.py`, `bfutures/` | Tutor and tools. `engine.py` is the core the web and app versions will reuse |
| `training/` | Fine-tuning and merge scripts |
| `configs/books.json` | The 28 books and their links |
| `data/` | Raw books, extracted text, datasets (books are excluded from git) |
| `research/` | Problem log, risks, model comparison, publication plan, ethics, diary, results |
| `docs/` | Setup, architecture, roadmap, download checklist |
