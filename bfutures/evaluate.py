"""Score one system on a test file. The same file must be used for every model."""
import csv
import re
import time
from collections import Counter
from datetime import datetime

from . import config, engine, llm
from .search import Index
from .textutil import normalise, tamil_share, words

NUMBER = re.compile(r"-?\d+(?:,\d+)*(?:\.\d+)?(?:\s*/\s*\d+)?")


def last_number(text):
    found = NUMBER.findall(text)
    if not found:
        return None
    top, _, bottom = found[-1].replace(",", "").replace(" ", "").partition("/")
    if bottom and float(bottom) == 0:
        return None
    return float(top) / float(bottom or 1)


def char_f(prediction, reference, max_n=6, beta=2):
    """A simple character n-gram F score. Use sacrebleu chrF++ for paper figures."""
    p, r = " ".join(normalise(prediction).split()), " ".join(normalise(reference).split())
    scores = []
    for n in range(1, max_n + 1):
        a = Counter(p[i:i + n] for i in range(len(p) - n + 1))
        b = Counter(r[i:i + n] for i in range(len(r) - n + 1))
        if not b:
            continue
        hit = sum((a & b).values())
        precision, recall = hit / max(1, sum(a.values())), hit / sum(b.values())
        denom = beta ** 2 * precision + recall
        scores.append((1 + beta ** 2) * precision * recall / denom if denom else 0.0)
    return sum(scores) / len(scores) if scores else 0.0


def support(prediction, reference):
    """Share of the reference answer's words that appear in the prediction (0 to 1).
    Credits a correct passage taken from another page; it is not a correctness score."""
    want = set(words(reference))
    return len(want & set(words(prediction))) / len(want) if want else None


def correct(row, prediction):
    """Automatic right/wrong only where it is defensible; otherwise None (human marking)."""
    if row["type"] == "numeric":
        want, got = last_number(row["answer"]), last_number(prediction)
        if want is None:
            return None
        return got is not None and abs(want - got) < 1e-6
    return None


def run(test_file, model=None, rag=True, tag=None):
    if not model and not rag:
        raise SystemExit("Choose --model, or keep retrieval on for the search-only baseline.")
    if rag and not config.CHUNKS.exists():
        raise SystemExit("No index yet. Run extract and index first.")
    if model and llm.local_models() is None:
        raise SystemExit("Ollama is not running.")
    index = Index(config.read_jsonl(config.CHUNKS)) if rag else None
    rows = config.read_jsonl(test_file)
    if not rows:
        raise SystemExit("The test file is empty.")
    items = []
    for row in rows:
        row = {"class": None, "subject": None, "answer": "", "type": "short", **row}
        lang = "ta" if row["medium"] == "ta" else "en" if row["medium"] == "en" else None
        start = time.perf_counter()
        out = engine.answer(index, row["question"], model, cls=row["class"],
                            subject=row["subject"], lang=lang, rag=rag)
        seconds = time.perf_counter() - start
        hit = None
        if rag and row.get("source_book") and row.get("page"):
            hit = any(s["book"] == row["source_book"] and s["page"] == int(row["page"])
                      for s in out["sources"])
        refused = None if row.get("in_scope", True) else not out["found"]
        near = None
        if rag and row.get("source_book") and row.get("page"):
            near = any(s["book"] == row["source_book"] and abs(s["page"] - int(row["page"])) <= 1
                       for s in out["sources"])
        items.append({**row, "retrieval_near": near, "answer_support": support(out["answer"], row["answer"]),
                      "refused_correctly": refused, "prediction": out["answer"], "found": out["found"], "seconds": round(seconds, 3),
                      "char_f": round(char_f(out["answer"], row["answer"]), 4),
                      "correct": correct(row, out["answer"]), "retrieval_hit": hit,
                      "tamil_share": round(tamil_share(out["answer"]), 3)})

    def mean(values):
        values = [v for v in values if v is not None]
        return round(sum(values) / len(values), 4) if values else ""

    name = tag or f"{model or 'search-only'}{'+rag' if rag and model else ''}"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    safe = re.sub(r"[^\w.+-]", "_", name)
    config.write_jsonl(config.RESULTS / f"eval-{safe}-{stamp}.jsonl", items)
    summary = {"run": stamp, "system": name, "model": model or "", "rag": rag, "test_file": str(test_file),
               "n": len(items), "numeric_accuracy": mean(i["correct"] for i in items),
               "char_f": mean(i["char_f"] for i in items),
               "retrieval_hit": mean(i["retrieval_hit"] for i in items),
               "retrieval_near": mean(i["retrieval_near"] for i in items),
               "answer_support": mean(i["answer_support"] for i in items),
               "answered": mean(i["found"] for i in items),
               "refused_correctly": mean(i["refused_correctly"] for i in items),
               "tamil_share_on_ta": mean(i["tamil_share"] for i in items if i["medium"] == "ta"),
               "mean_seconds": mean(i["seconds"] for i in items)}
    path = config.RESULTS / "summary.csv"
    new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=summary.keys())
        if new:
            writer.writeheader()
        writer.writerow(summary)
    for key, value in summary.items():
        print(f"{key:20} {value}")
    return summary
