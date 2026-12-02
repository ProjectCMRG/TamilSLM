# Small model comparison

## Candidates

Facts were read from the linked pages or search results on 2026-12-01. "Check" means not confirmed on the model's own card. Re-read every card before training.

| Model (Hugging Face id) | Size | Licence | Role | To check |
|---|---|---|---|---|
| [Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) | 0.8B (page metadata 0.9B) | Apache-2.0 | Smallest option | Tamil not named; card lists 201 languages |
| [Qwen/Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | 2B | Check | Main candidate | Licence, Tamil quality |
| [Qwen/Qwen3.5-4B](https://huggingface.co/Qwen/Qwen3.5-4B) | 4B | Check | Upper range | Speed on 8 GB CPU |
| [google/gemma-4-E2B-it](https://huggingface.co/collections/google/gemma-4) | 2.3B effective, 5.1B with embeddings | Apache-2.0 | Main candidate | Tamil not named; 140+ pre-training languages |
| [google/gemma-4-E4B-it](https://huggingface.co/collections/google/gemma-4) | 4.5B effective, 8B with embeddings | Apache-2.0 | Upper range | Likely tight on 8 GB |
| [Timegravity/tamil-lm-2b-instruct](https://huggingface.co/Timegravity/tamil-lm-2b-base) | 2B | Check (base repo is Apache-2.0) | Tamil-adapted baseline | Instruct repo page not opened; preview release |
| [murai-labs/agaram-2.5b-instruct](https://arxiv.org/abs/2610.18420) | 2.53B | Apache-2.0 per paper | Tamil-first baseline | Repo id not read verbatim; authors say factual knowledge is an open problem |
| [sarvamai/sarvam-1](https://huggingface.co/sarvamai/sarvam-1) | 2B (metadata 3B) | Sarvam non-commercial | Research baseline only | Base model: no chat template, so not usable with the current script as is |
| [CohereLabs/tiny-aya-fire](https://huggingface.co/CohereLabs/tiny-aya-fire/blob/main/README.md) | 3.35B | Check (expected non-commercial) | South Asian baseline | Licence, access terms, Tamil results |

Newer custom architectures may need a newer `transformers` or `llama.cpp` than listed here. Run a 20-row trial for each model before a full run.

## Systems to compare, for each model

1. Search only, no model (already works: `bf.py eval test.jsonl`)
2. Model alone (`--model X --no-rag`)
3. Model with retrieval (`--model X`)
4. Fine-tuned model alone
5. Fine-tuned model with retrieval

## Rules for a fair comparison

- Same chapter-wise split, same prompt, same quantisation level, same test machine (8 GB RAM, CPU).
- The test file is frozen before any tuning. Tune on validation only.
- Report Tamil, English and bilingual separately, and Maths and Science separately.
- Repeat training with 3 seeds where compute allows; report mean and spread, with confidence intervals.

## Measures

| Measure | Source |
|---|---|
| Numeric answer accuracy | automatic (last number in the reply) |
| Retrieval hit (right textbook page) | automatic |
| Character n-gram score; use chrF++ from `sacrebleu` for papers | automatic, to be added for chrF++ |
| Share of Tamil script in Tamil answers | automatic |
| Factual correctness, clarity, grade suitability | two teachers, blind to the model; report agreement |
| Seconds per answer | automatic (includes model loading on the first question) |
| Peak RAM, tokens per second, file size | measure manually; not yet automated |

Evaluation through `bf.py eval` uses Ollama, so each model must first be converted to GGUF (see `training/README.md`).
