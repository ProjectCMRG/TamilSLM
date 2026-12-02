"""LoRA / QLoRA fine-tuning. Same script and data for every model being compared.

Example (GPU server):
  python -m training.finetune --model Qwen/Qwen3.5-2B --data data/qa/splits --out runs/qwen35-2b --4bit
"""
import argparse
import csv
import json
import time
from datetime import datetime
from pathlib import Path

from bfutures import config, engine

# Parts of multimodal models that text fine-tuning must leave alone.
SKIP = ("vision", "visual", "audio", "lm_head", "embed", "mm_projector", "multi_modal")


def to_messages(row, passages):
    """Same prompt as the tutor uses, so training matches real use."""
    lang = "ta" if row["medium"] == "ta" else "en"
    context = []
    if row.get("source_book") and row.get("page"):
        context = passages.get((row["source_book"], int(row["page"])), [])[:3]
    messages = engine.messages(row["question"], context, lang)
    if row["medium"] == "bi":
        messages[0]["content"] = messages[0]["content"].replace(
            "reply in English", "reply in both Tamil and English")
    return messages, [{"role": "assistant", "content": row["answer"]}]


def token_ids(tokenizer, messages, add_generation_prompt):
    out = tokenizer.apply_chat_template(messages, tokenize=True, return_dict=True,
                                        add_generation_prompt=add_generation_prompt)
    ids = out["input_ids"]
    return ids[0] if ids and isinstance(ids[0], list) else ids


def encode(tokenizer, row, passages, max_length):
    prompt, reply = to_messages(row, passages)
    start = token_ids(tokenizer, prompt, True)
    full = token_ids(tokenizer, prompt + reply, False)
    if full[:len(start)] != start:
        raise ValueError("chat template: prompt is not a prefix of the full conversation; "
                         "check this model's template before training")
    if len(full) > max_length or len(full) == len(start):
        return None  # never cut an answer in half
    return {"input_ids": full, "labels": [-100] * len(start) + full[len(start):]}


def collate(pad_id):
    def pad(batch):
        import torch
        width = max(len(x["input_ids"]) for x in batch)

        def stack(key, fill):
            return torch.tensor([x[key] + [fill] * (width - len(x[key])) for x in batch])
        ids = stack("input_ids", pad_id)
        mask = torch.tensor([[1] * len(x["input_ids"]) + [0] * (width - len(x["input_ids"])) for x in batch])
        return {"input_ids": ids, "attention_mask": mask, "labels": stack("labels", -100)}
    return pad


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="Hugging Face id or local folder")
    p.add_argument("--data", default=str(config.QA / "splits"))
    p.add_argument("--out", required=True)
    p.add_argument("--epochs", type=float, default=3)
    p.add_argument("--batch-size", type=int, default=4)
    p.add_argument("--grad-accum", type=int, default=4)
    p.add_argument("--lr", type=float, default=2e-4)
    p.add_argument("--lora-r", type=int, default=16)
    p.add_argument("--max-length", type=int, default=2048)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--4bit", dest="four_bit", action="store_true", help="QLoRA (NVIDIA GPU)")
    args = p.parse_args(argv)

    import torch
    import transformers
    from peft import LoraConfig, get_peft_model, prepare_model_for_kbit_training

    transformers.set_seed(args.seed)
    gpu = torch.cuda.is_available()
    if args.four_bit and not gpu:
        raise SystemExit("--4bit needs an NVIDIA GPU")
    bf16 = gpu and torch.cuda.is_bf16_supported()

    tokenizer = transformers.AutoTokenizer.from_pretrained(args.model)
    if tokenizer.chat_template is None:
        raise SystemExit("This model has no chat template (a base model). Add one before comparing it.")
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    options = {"dtype": torch.bfloat16 if bf16 else torch.float32}
    if args.four_bit:
        options["quantization_config"] = transformers.BitsAndBytesConfig(
            load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
            bnb_4bit_compute_dtype=torch.bfloat16 if bf16 else torch.float16)
        options["device_map"] = {"": 0}
    try:
        model = transformers.AutoModelForCausalLM.from_pretrained(args.model, **options)
    except ValueError:
        model = transformers.AutoModelForImageTextToText.from_pretrained(args.model, **options)
    model.config.use_cache = False
    if args.four_bit:
        model = prepare_model_for_kbit_training(model)

    wanted = (torch.nn.Linear,)
    if args.four_bit:
        import bitsandbytes
        wanted += (bitsandbytes.nn.Linear4bit,)
    targets = [n for n, m in model.named_modules()
               if isinstance(m, wanted + (transformers.pytorch_utils.Conv1D,))
               and not any(s in n.lower() for s in SKIP)]
    if not targets:
        raise SystemExit("No trainable text layers found")
    model = get_peft_model(model, LoraConfig(
        r=args.lora_r, lora_alpha=2 * args.lora_r, lora_dropout=0.05,
        target_modules=targets, task_type="CAUSAL_LM"))
    model.print_trainable_parameters()

    passages = {}
    if config.CHUNKS.exists():
        for c in config.read_jsonl(config.CHUNKS):
            passages.setdefault((c["book"], c["page"]), []).append(c["text"])
    if not passages:
        print("WARNING: no textbook index found, so training rows carry no passages. "
              "Run bf.py extract and index first for retrieval-style training.")
    data = {}
    for part in ("train", "val"):
        rows = config.read_jsonl(Path(args.data) / f"{part}.jsonl")
        encoded = [encode(tokenizer, r, passages, args.max_length) for r in rows]
        data[part] = [e for e in encoded if e]
        print(f"{part}: {len(data[part])} used, {len(rows) - len(data[part])} too long and skipped")
        if not data[part]:
            raise SystemExit(f"No usable {part} rows")

    training = transformers.TrainingArguments(
        output_dir=args.out, num_train_epochs=args.epochs, learning_rate=args.lr,
        per_device_train_batch_size=args.batch_size, per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum, logging_steps=10, eval_strategy="epoch",
        save_strategy="epoch", save_total_limit=2, load_best_model_at_end=True,
        metric_for_best_model="eval_loss", greater_is_better=False,
        bf16=bf16, fp16=gpu and not bf16, use_cpu=not gpu, report_to=[], seed=args.seed)
    trainer = transformers.Trainer(model=model, args=training, train_dataset=data["train"],
                                   eval_dataset=data["val"], data_collator=collate(tokenizer.pad_token_id))
    if gpu:
        torch.cuda.reset_peak_memory_stats()
    start = time.time()
    result = trainer.train()
    metrics = trainer.evaluate()

    adapter = Path(args.out) / "adapter"
    model.save_pretrained(adapter)
    tokenizer.save_pretrained(adapter)
    record = {"run": datetime.now().isoformat(timespec="seconds"), "model": args.model, "out": args.out,
              "train_rows": len(data["train"]), "val_rows": len(data["val"]),
              "train_loss": round(result.training_loss, 4), "val_loss": round(metrics["eval_loss"], 4),
              "minutes": round((time.time() - start) / 60, 2),
              "peak_gpu_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2) if gpu else "",
              "settings": json.dumps(vars(args)), "torch": torch.__version__,
              "transformers": transformers.__version__}
    config.RESULTS.mkdir(parents=True, exist_ok=True)
    log = config.RESULTS / "training_runs.csv"
    new = not log.exists()
    with open(log, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=record.keys())
        if new:
            writer.writeheader()
        writer.writerow(record)
    print(f"Adapter saved to {adapter}")


if __name__ == "__main__":
    main()
