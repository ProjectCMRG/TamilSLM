"""Merge a LoRA adapter into its base model, ready for GGUF conversion."""
import argparse

p = argparse.ArgumentParser()
p.add_argument("--model", required=True, help="the base model used for training")
p.add_argument("--adapter", required=True)
p.add_argument("--out", required=True)
args = p.parse_args()

import transformers
from peft import PeftModel

try:
    base = transformers.AutoModelForCausalLM.from_pretrained(args.model, dtype="auto")
    processor = None
except ValueError:
    base = transformers.AutoModelForImageTextToText.from_pretrained(args.model, dtype="auto")
    processor = transformers.AutoProcessor.from_pretrained(args.model)
merged = PeftModel.from_pretrained(base, args.adapter).merge_and_unload()
merged.save_pretrained(args.out)
transformers.AutoTokenizer.from_pretrained(args.adapter).save_pretrained(args.out)
if processor:
    processor.save_pretrained(args.out)
print(f"Merged model saved to {args.out}")
