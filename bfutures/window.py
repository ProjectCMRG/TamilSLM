"""Offline tutor window. Uses tkinter (included with Python on Windows), no internet.

Tamil is drawn by the operating system's text engine here, so letters join correctly,
which a terminal cannot do. The answer logic is the same engine.answer as the terminal.
"""
import queue
import threading
import tkinter as tk
from tkinter import ttk

from . import config, engine, llm
from .search import Index

FONT = ("Nirmala UI", 15)  # ships with Windows 8 and later; has Tamil
SMALL = ("Nirmala UI", 11)
CLASSES = ["all", "6", "7", "8"]
SUBJECTS = ["all", "maths", "science"]


def ask(index, question, cls, subject, model=None):
    """Run one question; returns (text, source line). Kept apart from the window so it can be tested."""
    result = engine.answer(index, question, model, None if cls == "all" else int(cls),
                           None if subject == "all" else subject)
    sources = "   ".join(f"[{s['book']}, page {s['page']}]" for s in result["sources"])
    return result["answer"], (f"Source: {sources}" if sources else "")


def run(model=None, cls=None, subject=None):
    if not config.CHUNKS.exists():
        raise SystemExit("No index yet. Run extract_windows.bat first.")
    if model:
        names = llm.local_models()
        if names is None:
            raise SystemExit("Ollama is not running on this computer. Start it, or run without --model.")
        if model not in names and f"{model}:latest" not in names:
            raise SystemExit(f"Model '{model}' is not installed. Installed: {', '.join(names) or 'none'}")
    index = Index(config.read_jsonl(config.CHUNKS))

    root = tk.Tk()
    root.title("Building Futures tutor (offline)")
    root.geometry("900x650")
    top = ttk.Frame(root, padding=8)
    top.pack(fill="x")
    ttk.Label(top, text="Class").pack(side="left")
    cls_box = ttk.Combobox(top, values=CLASSES, width=5, state="readonly")
    cls_box.set(str(cls) if cls else "all")
    cls_box.pack(side="left", padx=(4, 12))
    ttk.Label(top, text="Subject").pack(side="left")
    subject_box = ttk.Combobox(top, values=SUBJECTS, width=9, state="readonly")
    subject_box.set(subject or "all")
    subject_box.pack(side="left", padx=4)
    ttk.Label(top, text=f"Mode: {'model ' + model if model else 'textbook search only'}").pack(side="right")

    bar = ttk.Frame(root, padding=(8, 0))
    bar.pack(fill="x")
    entry = tk.Entry(bar, font=FONT)
    entry.pack(side="left", fill="x", expand=True)
    entry.focus_set()
    button = ttk.Button(bar, text="Ask")
    button.pack(side="left", padx=(8, 0))

    out = tk.Text(root, font=FONT, wrap="word", padx=10, pady=10, state="disabled")
    out.pack(fill="both", expand=True, padx=8, pady=8)
    source = ttk.Label(root, font=SMALL, padding=(8, 0, 8, 8))
    source.pack(fill="x")

    def show(text, src):
        out.configure(state="normal")
        out.delete("1.0", "end")
        out.insert("1.0", text)
        out.configure(state="disabled")
        source.configure(text=src)
        button.state(["!disabled"])

    done = queue.Queue()  # the worker thread never touches the window itself

    def poll():
        try:
            show(*done.get_nowait())
        except queue.Empty:
            pass
        root.after(100, poll)

    def work(question, class_choice, subject_choice):
        try:
            text, src = ask(index, question, class_choice, subject_choice, model)
        except (OSError, KeyError, ValueError) as e:
            text, src = f"The model did not answer: {e}", ""
        done.put((text, src))

    def go(_event=None):
        question = entry.get().strip()
        if not question:
            return
        button.state(["disabled"])
        show("Searching...", "")
        button.state(["disabled"])  # show() turns the button back on
        threading.Thread(target=work, args=(question, cls_box.get(), subject_box.get()), daemon=True).start()

    button.configure(command=go)
    entry.bind("<Return>", go)
    poll()
    show("Type a question in Tamil or English and press Enter.", "")
    root.mainloop()
