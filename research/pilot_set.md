# Pilot question set and search-only baseline (2026-12-02)

## What it is
`data/qa/pilot_draft.jsonl`, built by `scripts/make_pilot_draft.py`: 48 rows, 24 English and 24 Tamil, from 24 matched questions.

| Part | Rows | How made |
|---|---|---|
| Concept questions (7 maths, 9 science, each in English and Tamil) | 32 | Question written by hand; the answer is copied word for word from the cited textbook page in the same language. The script checks that each answer is on that page. |
| Numeric maths questions (8, each in English and Tamil) | 16 | Question written by hand; answer computed by the script; the concept is on the cited page. Tamil answers are written by hand, short and simple. |

Classes 6, 7 and 8, Maths and Science, 17 different chapter groups. Chapter numbers were read from each book's contents page and section numbers (the PDFs have no bookmarks).

## What it is not
- **Not reviewed:** every row has an empty `reviewed_by`. A teacher must check wording, level and Tamil before any row counts as research data.
- **Too small:** the chapter-wise split gives train 32, val 6, test 10 rows (2 chapters). A paper needs hundreds of rows over many chapters.
- **Easy by design:** concept answers are single textbook sentences, so retrieval and exact-wording scores will look better than they would on real student questions.
- **Same topics in both languages:** English and Tamil rows are matched pairs, so a language comparison here is about the same questions, which is useful, but the sample is tiny.

## Search-only baseline (no model), run on 2026-12-02
Same prompt and code as the terminal tutor (`bf.py eval`). Pipeline check only.

| Rows | Retrieval hit (right book and page) | Character F-score | Numeric accuracy | Tamil script share in Tamil answers |
|---|---|---|---|---|
| Test split, 10 | 0.50 | 0.393 | 0.00 | 0.975 |
| All 48 | 0.54 | 0.407 | 0.06 | 0.986 |

By group (all 48 rows): English maths 7 of 15 pages hit, English science 6 of 9, Tamil maths 7 of 15, Tamil science 6 of 9.

Reading the numbers: the hit rate is strict. Several misses returned a nearby page of the right chapter (for example the page before the definition). Numeric accuracy is near zero because search-only shows a passage and cannot compute. A model is needed for that.
