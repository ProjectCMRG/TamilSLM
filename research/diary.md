# Research diary

## 2026-12-01
- Project folder created: textbook manifest, importer, extraction, search, terminal tutor, dataset splitter, evaluation, training and merge scripts.
- 18 automated tests pass. Training and merge scripts ran on a tiny random model on CPU (a code check, not a result).
- No real textbook or dataset processed yet. No candidate model downloaded or trained.

## 2026-12-02
- User downloaded all 28 PDFs and 28 EPUBs; setup passed (18 tests on Windows).
- Found the Tamil PDF text layer garbled (8.68% invalid vowel signs). Wrote bfutures/tamilpdf.py to decode by glyph: invalid signs fell to 0.090% (proxy, not human-checked).
- Also repaired English labels and maths signs (x, division) that had no mapping in the PDFs; reading now follows drawing order so two-column pages stay apart.
- Full run: 3,905 pages, 3,829 pass, 35 empty, 41 suspect; 8,739 search passages.
- Retrieval check: in-scope questions fine, 6 of 6 out-of-scope questions not refused (P-017).
- Duplicate Class 7 Term 2/3 Tamil Maths EPUB found (P-011). EPUBs judged unsuitable as the main source (P-010).
- 23 automated tests pass.
- Next: human check of Tamil pages (scripts/make_review_pack.py), look at flagged pages, build the refusal test set, start model comparison.


- Fixed answers starting mid-sentence (P-019): sentence-based chunks, page headers removed, answer starts at best sentence. New open problem: exercise pages rank above explanations (P-020).

- Pilot question set (48 rows, 24 English and 24 Tamil, unreviewed), chapter-wise split, search-only baseline (retrieval hit 0.54, char F 0.407 on all rows). Sentence splitter fixed for wrapped Tamil lines (P-019). GPU run sheet written (docs/GPU_RUN_SHEET.md). Problems P-021 to P-023 logged.

- No datasets existed, so built them from the books: bfutures/candidates.py (definition sentences to questions, English and Tamil; 1,048 candidates), scripts/make_numeric.py (252 computed problems), review sheet and apply_review.py. All unreviewed until a teacher checks them. Problems P-024 to P-026 logged.

- Review sheet came back (300 rows: 181 accept, 49 edit, 70 reject). apply_review.py now drops repeated questions. Reviewed set 227 rows: train 176, val 25, test 26. Reviewer name is blank in the sheet.
- P-017 and P-020 worked on: filler words no longer count towards coverage (test retrieval hit 0.35 to 0.42); out-of-scope test set added (28 questions): the tutor refuses only 5 of 28, a word-overlap gate cannot do better. Exercise penalty had no measurable effect on retrieval hit.
- Retrieval misses analysed: most return a valid page for the same concept. Added retrieval_near and answer_support metrics. Numeric review sheet (252 rows, research/numeric_review.csv) made; reviewers can fix the chapter (edited_chapter).
- Q&A for all books: maths worked examples extracted (637, English and Tamil) and added to the definition candidates; one review sheet per book (28 sheets, 1,937 rows, 300 already reviewed). Problems P-028, P-029 logged.
- Review window built (bfutures/reviewer.py, review_windows.bat, bf.py review): question, answer and source page side by side, F1-F5 keys, autosave, warnings for risky rows, --sample for a fixed random sample. Headless test passed.
- Answer-site plan: cloud workspace is blocked from samacheerguru.com, so scripts/fetch_answers.py + fetch_answers_windows.bat download the answer pages on the user's PC into data/raw/answers/. Parser to be written once real HTML is available. Logged as P-030.
- First copied answer chapter (Class 6 Term 1 Science ch 1, English) parsed into 69 rows (bfutures/answers.py); picture items typed from screenshots; rows appear in c6-t1-en-science review sheet with pattern book-back.
- Second copied chapter: Class 6 Term 1 Science ch 1 in Tamil (68 rows, 7 typed from screenshots; one grid answer missing on the site). Chapter page numbers are now smoothed (answers.smooth); make_review_sheets keeps marks already made in the review window.
- Third copied chapter: Class 6 Term 1 Science ch 2 Force and Motion, English (61 rows, 6 from screenshots). Parser now joins wrapped answer lines and cleans math-italic letters.
