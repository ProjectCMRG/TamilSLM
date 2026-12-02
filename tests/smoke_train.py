"""Run the real training and merge scripts on a tiny random model built locally.

Checks that the code runs with the installed libraries. It says nothing about model quality.
Usage: python -m tests.smoke_train
"""
import subprocess
import sys
import tempfile
from pathlib import Path

from tokenizers import Tokenizer, models, pre_tokenizers, trainers
from transformers import GPT2Config, GPT2LMHeadModel, PreTrainedTokenizerFast

from bfutures import config, qa
from training import finetune

TEMPLATE = ("{% for m in messages %}<s> {{ m['role'] }} : {{ m['content'] }} </s> {% endfor %}"
            "{% if add_generation_prompt %}<s> assistant : {% endif %}")

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    config.RESULTS = tmp / "results"  # do not mix smoke runs with research results
    config.CHUNKS = tmp / "none.jsonl"
    rows, errors = qa.validate(qa.load(config.QA / "format_example.jsonl"))
    assert not errors, errors
    for part, items in qa.split(rows).items():
        config.write_jsonl(tmp / "data" / f"{part}.jsonl", items)
    tok = Tokenizer(models.WordLevel(unk_token="<unk>"))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    text = [f"{r['question']} {r['answer']} user system assistant :" for r in rows]
    tok.train_from_iterator(text, trainers.WordLevelTrainer(special_tokens=["<unk>", "<pad>", "<s>", "</s>"]))
    fast = PreTrainedTokenizerFast(tokenizer_object=tok, unk_token="<unk>", pad_token="<pad>",
                                   bos_token="<s>", eos_token="</s>", chat_template=TEMPLATE)
    base = tmp / "base"
    fast.save_pretrained(base)
    GPT2LMHeadModel(GPT2Config(vocab_size=len(fast), n_positions=512, n_embd=32, n_layer=2, n_head=2,
                               bos_token_id=2, eos_token_id=3)).save_pretrained(base)
    finetune.main(["--model", str(base), "--data", str(tmp / "data"), "--out", str(tmp / "run"),
                   "--epochs", "1", "--max-length", "512"])
    subprocess.run([sys.executable, "-m", "training.merge", "--model", str(base),
                    "--adapter", str(tmp / "run" / "adapter"), "--out", str(tmp / "merged")], check=True)
    assert (tmp / "merged" / "config.json").exists()
    print("SMOKE TRAINING PASSED")
