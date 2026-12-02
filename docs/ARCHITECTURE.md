# Architecture

```
PDF books -> importer -> glyph-level page reader (+ optional OCR) -> quality filter -> chunks
                                                                       |
question -> language detection -> BM25 search (class, subject, medium) -+-> not found? say so
                                                                       |
                                     local model through Ollama (optional)
                                                                       v
                                                answer + book and page
```

Decisions and reasons:

| Decision | Reason | Revisit when |
|---|---|---|
| Retrieval plus fine-tuning, compared separately | Facts come from the book; training shapes language and style | Comparison results arrive |
| BM25 with Tamil character n-grams, standard library only | Runs on any PC and gives a baseline | Add embeddings, hybrid, graph or multi-step retrieval as measured experiments |
| Read PDFs by glyph (`bfutures/tamilpdf.py`), not by the PDF's text map | The Tamil text map is wrong (8.7% invalid signs); glyph decoding gave 0.09% | A human check of sample pages shows errors, or the books are re-issued with fixed fonts |
| One `engine.answer` function | Terminal, web and app behave the same | Web phase |
| Ollama at 127.0.0.1 only | Simple offline serving | If llama.cpp directly is faster on school PCs |
| Answers in the question's language | Matches the medium | `bi` mode in the tutor is not built yet; Tanglish is treated as English |

Known gaps: no EPUB reader, no chapter detection, no calculator for arithmetic, no figures, English-medium search only for English questions.
