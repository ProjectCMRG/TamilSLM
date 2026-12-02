# Run sheet: college GPU server

Written 2026-12-02. **Nothing here has been run on a GPU yet.** The training script was only checked on a tiny random model on CPU, and 4-bit mode, Qwen3.5, Gemma 4 and GGUF conversion are untested. Do step 3 (one 20-row trial per model) before any full run, and write every failure in the problem log.

## 0. What the data is today
`data/qa/pilot_draft.jsonl` has 48 draft rows (train 32, val 6, test 10). They test the pipeline only: no teacher has reviewed them, the test split is two chapters, and results from it must not be reported. Replace them with reviewed data (your datasets plus teacher-checked drafts) and run `python bf.py qa <files>` again before any result that goes in a paper.

## 1. Copy the project to the server
Copy the project folder without `.venv`, `textbooks` and `runs`. It needs `data/processed/chunks.jsonl`, `data/qa/splits/` and `configs/`. Textbooks are copyrighted: keep them off shared servers if the college rules say so.

## 2. Set up (Ubuntu)
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
# install the CUDA build of torch that matches the driver (nvidia-smi shows it), then:
pip install -r requirements-train.txt
python -m tests.smoke_train       # must pass before anything else
```

## 3. Trial per model (20 rows, minutes not hours)
```bash
head -20 data/qa/splits/train.jsonl > /tmp/trial.jsonl && mkdir -p /tmp/trial && cp /tmp/trial.jsonl /tmp/trial/train.jsonl
cp data/qa/splits/val.jsonl /tmp/trial/val.jsonl
python -m training.finetune --model Qwen/Qwen3.5-0.8B --data /tmp/trial --out runs/trial-q08 --epochs 1 --4bit
```
Check that the model loads, loss goes down, an adapter is written and `research/results/training_runs.csv` gets a row. Repeat for each candidate in `research/model_comparison.md` (re-read each model card first: licence, chat template, Tamil).

## 4. Full run, same settings for every model
```bash
python -m training.finetune --model <HF id> --out runs/<name> --4bit --seed 42
python -m training.merge --model <HF id> --adapter runs/<name>/adapter --out runs/<name>-merged
```
Use the same data, epochs and seeds for all models. Three seeds (42, 43, 44) where time allows.

## 5. Convert and score on the school-PC setting
Convert to GGUF and load in Ollama as in `training/README.md`, then on the 8 GB CPU test machine:
```bash
python bf.py eval data/qa/splits/test.jsonl --tag search-only                      # system 1: search only
python bf.py eval data/qa/splits/test.jsonl --model <base-name> --no-rag --tag <name>-base-alone
python bf.py eval data/qa/splits/test.jsonl --model <base-name> --tag <name>-base-rag
python bf.py eval data/qa/splits/test.jsonl --model <tuned-name> --no-rag --tag <name>-tuned-alone
python bf.py eval data/qa/splits/test.jsonl --model <tuned-name> --tag <name>-tuned-rag
```
Each run adds a row to `research/results/summary.csv`.

## 6. Keep the test set honest
Run `python scripts/freeze_test.py` when the test set is final and keep `research/results/split_checksums.txt`. Tune only on `val`. Do not look at test answers while choosing settings.

## 7. Bring results back
Copy `research/results/` and the problem log entries back to the project folder. Stop the cloud or server session when training is not running.

Note: train only on teacher-reviewed rows (data/qa/reviewed.jsonl after scripts/apply_review.py). Auto-extracted candidates are about 70% sensible before review.
