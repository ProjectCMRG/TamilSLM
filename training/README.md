# Training

```bash
python bf.py qa data/qa/your_file.csv
python -m training.finetune --model Qwen/Qwen3.5-0.8B --out runs/q08 --4bit
python -m training.merge --model Qwen/Qwen3.5-0.8B --adapter runs/q08/adapter --out runs/q08-merged
```

Every run is appended to `research/results/training_runs.csv`. Start with the smallest model.

## To Ollama (check these against the current llama.cpp and Ollama documentation)
```bash
python llama.cpp/convert_hf_to_gguf.py runs/q08-merged --outfile q08.gguf
llama.cpp/build/bin/llama-quantize q08.gguf q08-q4.gguf Q4_K_M
printf 'FROM ./q08-q4.gguf\n' > Modelfile
ollama create bf-q08 -f Modelfile
```
After creating it, check that the chat template is correct by comparing one reply with the Hugging Face model.

Limits: only tested on a tiny random model on CPU. 4-bit mode, multimodal models (Qwen3.5, Gemma 4) and GGUF conversion are untested.
