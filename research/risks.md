# Expected risks (not yet observed)

Keep these separate from the problem log. When one actually happens, record it with evidence using `python bf.py problem add`.

| Risk | How to check early | Planned response |
|---|---|---|
| Tamil PDF text layer is garbled (legacy fonts, wrong character order) | `bf.py extract`, then read `research/results/extraction_report.csv` and 10 random pages by eye | Try the EPUB files (needs an EPUB reader added), or `extract --ocr` with Tesseract `tam`; report character error rate on hand-corrected pages |
| Equations, fractions, tables and diagrams are lost in extraction | Compare 10 maths pages with the extracted text | Hand-correct, or a math-aware OCR; mark figure-dependent questions |
| Tamil script displays wrongly in the terminal | Run the tutor on an actual school PC before building further | `/save` to a browser page; try other terminals; this may favour the web or app front end |
| Tutor is too slow on an 8 GB PC without GPU | Time each quantised model on the real target machine | Smaller model, shorter context, search-only fallback |
| Model gives confident wrong answers, especially sums | Teacher marking of a fixed test set | Retrieval grounding, calculator for arithmetic, refusal, teacher review |
| Too few reviewed question-answer pairs | Count per class, subject, medium and chapter | Recruit teachers; label machine-generated data and keep it out of the test set |
| Test questions leak into training | `bf.py qa` splits by chapter | Also keep a teacher-written test set that is never used for tuning |
| Textbook copyright limits release of data or weights | Ask the Textbook Corporation / SCERT in writing | Publish code and statistics only until permission is given |
| Model licence blocks distribution to schools | Read each model card before training | Prefer Apache-2.0 models for deployment |
