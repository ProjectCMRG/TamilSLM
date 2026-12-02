"""Interactive terminal tutor. Questions are not saved to disk."""
import html

from . import config, engine, llm
from .search import Index

HELP = """Type a question in Tamil or English.
  /class 6|7|8|all      /subject maths|science|all
  /save   write the last answer to answer.html (use if Tamil looks broken here)
  /help   /quit"""


def run(model=None, cls=None, subject=None):
    if not config.CHUNKS.exists():
        raise SystemExit("No index yet. Run: python bf.py extract  then  python bf.py index")
    index = Index(config.read_jsonl(config.CHUNKS))
    if model:
        names = llm.local_models()
        if names is None:
            raise SystemExit("Ollama is not running on this computer. Start it, or run without --model.")
        if model not in names and f"{model}:latest" not in names:
            raise SystemExit(f"Model '{model}' is not installed. Installed: {', '.join(names) or 'none'}")
    mode = f"model {model}" if model else "textbook search only (no model)"
    print(f"Building Futures tutor, offline, {mode}\n{HELP}")
    last = None
    while True:
        try:
            line = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not line:
            continue
        command, _, value = line.partition(" ")
        if command == "/quit":
            return
        if command == "/help":
            print(HELP)
        elif command == "/class" and value in {"6", "7", "8", "all"}:
            cls = None if value == "all" else int(value)
            print("Class:", value)
        elif command == "/subject" and value in {"maths", "science", "all"}:
            subject = None if value == "all" else value
            print("Subject:", value)
        elif command == "/save" and last:
            q, text = map(html.escape, last)
            (config.ROOT / "answer.html").write_text(
                f'<!doctype html><meta charset="utf-8"><h3>{q}</h3><p style="white-space:pre-wrap">{text}</p>',
                encoding="utf-8")
            print("Saved answer.html")
        elif command.startswith("/"):
            print("Unknown or incomplete command. Type /help")
        else:
            try:
                result = engine.answer(index, line, model, cls, subject)
            except (OSError, KeyError, ValueError) as e:
                print(f"The model did not answer: {e}")
                continue
            print("\n" + result["answer"])
            for s in result["sources"]:
                print(f"  [source: {s['book']}, PDF page {s['page']}]")
            last = (line, result["answer"])
