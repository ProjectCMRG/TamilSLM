"""Review window: check question-answer rows against the textbook page, one keypress each.

Reads the per-book sheets (research/review_by_book/*.csv), shows the row beside the textbook
page text it came from, and saves after every decision, so work is never lost and can stop
at any time. Uses tkinter (included with Python on Windows); no internet.
"""
import csv
import random
import re
from pathlib import Path

from . import config
from .textutil import tamil_share

FONT = ("Nirmala UI", 13)
SMALL = ("Nirmala UI", 10)
COLUMNS = ["id", "class", "subject", "medium", "chapter", "source_book", "page", "pattern", "question", "answer",
           "status", "edited_question", "edited_answer", "edited_chapter", "reviewer"]
OPENERS = ("therefore", "thus", "such ", "this ", "these ", "they ", "those ", "it ", "hence", "so ", "then ",
           "here ", "also ", "இவ்வாறு", "இந்த", "இவை", "இது ", "இதனால்", "இத்தகைய", "இதன்", "அவ்வாறு", "மேலும்", "எனவே")


def load(paths):
    """[(path, header, rows)] for every sheet; rows are dicts with all COLUMNS present."""
    sheets = []
    for path in sorted(paths):
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = [{c: r.get(c, "") or "" for c in COLUMNS} for r in csv.DictReader(f)]
        sheets.append((Path(path), rows))
    return sheets


def save(path, rows):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def warnings(row):
    """Quick reasons to look twice. Hints only; the reviewer decides."""
    out, answer, question = [], row["answer"], row["question"]
    if answer.lower().startswith(OPENERS) or answer.startswith(OPENERS[12:]):
        out.append("answer starts by pointing back at something earlier")
    if row["pattern"] in ("called", "defined", "is-a", "is"):
        term = question.removeprefix("What is ").removeprefix("What are ").removesuffix("?").removesuffix(" என்றால் என்ன")
        if term and term.lower() not in answer.lower():
            out.append("the asked term is not in the answer")
        if row["medium"] == "ta" and len(term.split()) == 1:
            out.append("one-word Tamil term: check that the full term is not longer")
    if row["medium"] == "ta" and tamil_share(answer) < 0.5 and row["pattern"] != "worked-example":
        out.append("answer is not mainly Tamil")
    if row["pattern"] == "worked-example" and re.search(r"\d \d [x×]|[+×−=] [+×−=]", answer):
        out.append("equation may have lost fractions or layout")
    return out


def todo(sheets, book="all", pattern="all", sample=0, seed=2026):
    """Rows still without a status as [(sheet index, row index)], optionally a fixed random sample per
    class/subject/medium (chosen from all rows so it does not change as you work)."""
    items = [(s, i) for s, (_, rows) in enumerate(sheets) for i in range(len(rows))
             if book in ("all", rows[i]["source_book"]) and pattern in ("all", rows[i]["pattern"])]
    if sample:
        groups = {}
        for s, i in items:
            r = sheets[s][1][i]
            groups.setdefault((r["class"], r["subject"], r["medium"]), []).append((s, i))
        rng, items = random.Random(seed), []
        for key in sorted(groups):
            items += rng.sample(groups[key], min(sample, len(groups[key])))
    return [(s, i) for s, i in items if not sheets[s][1][i]["status"].strip()]


def page_text(book, page):
    path = config.INTERIM / f"{book}.jsonl"
    if not path.exists():
        return "(textbook text not found; run extract first)"
    for p in config.read_jsonl(path):
        if p["page"] == int(page):
            return p["text"]
    return "(page not found)"


def decide(row, status, question, answer, reviewer):
    """Fill in a row. 'accept' with changed text becomes 'edit'."""
    if status == "accept" and (question.strip() != row["question"] or answer.strip() != row["answer"]):
        status = "edit"
    row["status"] = status
    row["reviewer"] = reviewer
    if status == "edit":
        row["edited_question"] = question.strip() if question.strip() != row["question"] else ""
        row["edited_answer"] = answer.strip() if answer.strip() != row["answer"] else ""
    return status


def run(paths=None, book="all", pattern="all", sample=0, reviewer=""):
    import tkinter as tk  # imported here so the checks above work on machines without a display
    from tkinter import ttk

    paths = paths or sorted((config.RESEARCH / "review_by_book").glob("*.csv"))
    if not paths:
        raise SystemExit("No review sheets. Run: python scripts/make_review_sheets.py")
    sheets = load(paths)
    queue = todo(sheets, book, pattern, sample)
    if not queue:
        raise SystemExit("Nothing left to review with these filters.")
    total_rows = sum(len(r) for _, r in sheets)
    root = tk.Tk()
    root.title("Building Futures: review questions and answers")
    root.geometry("1100x800")
    state = {"pos": 0, "history": []}
    name = tk.StringVar(value=reviewer)

    top = ttk.Frame(root, padding=6)
    top.pack(fill="x")
    ttk.Label(top, text="Your name").pack(side="left")
    ttk.Entry(top, textvariable=name, width=18).pack(side="left", padx=6)
    info = ttk.Label(top, font=SMALL)
    info.pack(side="right")

    warn = tk.Label(root, anchor="w", justify="left", fg="#b00020", font=SMALL, wraplength=1050)
    warn.pack(fill="x", padx=8)
    ttk.Label(root, text="Question (you can fix the text here)").pack(anchor="w", padx=8)
    q_box = tk.Text(root, height=3, font=FONT, wrap="word")
    q_box.pack(fill="x", padx=8, pady=(0, 6))
    ttk.Label(root, text="Answer (you can fix the text here)").pack(anchor="w", padx=8)
    a_box = tk.Text(root, height=7, font=FONT, wrap="word")
    a_box.pack(fill="x", padx=8, pady=(0, 6))
    buttons = ttk.Frame(root, padding=6)
    buttons.pack(fill="x")
    src_label = ttk.Label(root, font=SMALL)
    src_label.pack(anchor="w", padx=8)
    page_box = tk.Text(root, font=SMALL, wrap="word", bg="#f6f6f6")
    page_box.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    page_box.tag_configure("hit", background="#fff3a0")

    def current():
        s, i = queue[state["pos"]]
        return sheets[s][0], sheets[s][1], i

    def show():
        if state["pos"] >= len(queue):
            info.config(text="All done for this list.")
            for box in (q_box, a_box, page_box):
                box.delete("1.0", "end")
            return
        _, rows, i = current()
        row = rows[i]
        done = sum(bool(r["status"].strip()) for _, rs in sheets for r in rs)
        info.config(text=f"This list {state['pos'] + 1}/{len(queue)}   Reviewed overall {done}/{total_rows}")
        notes = warnings(row)
        warn.config(text=("Look twice: " + "; ".join(notes)) if notes else "")
        for box, text in ((q_box, row["question"]), (a_box, row["answer"])):
            box.delete("1.0", "end")
            box.insert("1.0", text)
        src_label.config(text=f"{row['source_book']}  page {row['page']}  chapter {row['chapter']}  [{row['pattern']}]")
        page_box.config(state="normal")
        page_box.delete("1.0", "end")
        text = page_text(row["source_book"], row["page"])
        page_box.insert("1.0", text)
        probe = " ".join(row["answer"].split())[:40]
        at = " ".join(text.split()).find(probe) if probe else -1
        if at >= 0:  # highlight where the answer starts on the page
            start = text.find(probe[:15])
            if start >= 0:
                page_box.tag_add("hit", f"1.0+{start}c", f"1.0+{start + len(probe)}c")
                page_box.see(f"1.0+{start}c")
        page_box.config(state="disabled")

    def act(status):
        if state["pos"] >= len(queue):
            return
        if status != "skip" and not name.get().strip():
            info.config(text="Type your name first (top left).")
            return
        path, rows, i = current()
        if status != "skip":
            before = dict(rows[i])
            decide(rows[i], status, q_box.get("1.0", "end"), a_box.get("1.0", "end"), name.get().strip())
            save(path, rows)
            state["history"].append((path, rows, i, before))
        state["pos"] += 1
        show()

    def back():
        if not state["history"]:
            return
        path, rows, i, before = state["history"].pop()
        rows[i].update(before)
        save(path, rows)
        state["pos"] = max(0, state["pos"] - 1)
        show()

    for label, status, key in (("Accept  (F1)", "accept", "<F1>"), ("Save my edit  (F2)", "edit", "<F2>"),
                               ("Reject  (F3)", "reject", "<F3>"), ("Skip  (F4)", "skip", "<F4>")):
        ttk.Button(buttons, text=label, command=lambda s=status: act(s)).pack(side="left", padx=4)
        root.bind(key, lambda _e, s=status: act(s))
    ttk.Button(buttons, text="Undo last  (F5)", command=back).pack(side="left", padx=12)
    root.bind("<F5>", lambda _e: back())
    show()
    root.mainloop()
