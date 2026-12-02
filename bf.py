"""Single command line entry point. Run: python bf.py --help"""
import argparse

from bfutures import config


def main(argv=None):
    config.utf8_console()
    p = argparse.ArgumentParser(prog="bf.py", description="Building Futures offline tutor and research tools")
    sub = p.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("books", help="check and sort textbook PDFs").add_subparsers(dest="action", required=True)
    b.add_parser("status")
    b.add_parser("import").add_argument("folder")
    a = b.add_parser("add")
    a.add_argument("file")
    a.add_argument("book_id")

    sub.add_parser("extract", help="PDF to text").add_argument("--ocr", action="store_true")
    sub.add_parser("index", help="build search chunks")

    w = sub.add_parser("window", help="tutor in a window (shows Tamil correctly)")
    w.add_argument("--model", help="name of a model installed in Ollama")
    w.add_argument("--class", dest="cls", type=int, choices=[6, 7, 8])
    w.add_argument("--subject", choices=["maths", "science"])

    r = sub.add_parser("review", help="window to check question-answer rows against the textbook page")
    r.add_argument("--book", default="all", help="book id, for example c6-t1-en-maths")
    r.add_argument("--pattern", default="all", help="called, defined, is-a, is, worked-example, calculated")
    r.add_argument("--sample", type=int, default=0, help="review only N random rows per class/subject/medium")
    r.add_argument("--reviewer", default="", help="your name, written into each row you review")

    c = sub.add_parser("chat", help="terminal tutor")
    c.add_argument("--model", help="name of a model installed in Ollama")
    c.add_argument("--class", dest="cls", type=int, choices=[6, 7, 8])
    c.add_argument("--subject", choices=["maths", "science"])

    sub.add_parser("qa", help="validate and split datasets").add_argument("files", nargs="+")

    e = sub.add_parser("eval", help="score a system")
    e.add_argument("test_file")
    e.add_argument("--model")
    e.add_argument("--no-rag", action="store_true")
    e.add_argument("--tag")

    pr = sub.add_parser("problem", help="research problem log").add_subparsers(dest="action", required=True)
    pr.add_parser("list")
    for name in ("add", "update"):
        s = pr.add_parser(name)
        s.add_argument("title" if name == "add" else "id")
        for f in ("stage", "problem", "evidence", "impact", "cause", "solution", "result", "paper"):
            s.add_argument(f"--{f}")
        s.add_argument("--status", choices=["open", "workaround", "solved"])
        if name == "update":
            s.add_argument("--note")

    args = vars(p.parse_args(argv))
    cmd, action = args.pop("cmd"), args.pop("action", None)
    if cmd == "books":
        from bfutures import books
        try:
            if action == "status":
                books.status()
            elif action == "import":
                books.import_folder(args["folder"])
            else:
                books.add(args["file"], args["book_id"])
                books.status()
        except (ValueError, OSError) as err:
            raise SystemExit(f"Error: {err}")
    elif cmd == "extract":
        from bfutures import extract
        extract.extract(args["ocr"])
    elif cmd == "index":
        from bfutures import extract
        extract.build_chunks()
    elif cmd == "chat":
        from bfutures import tutor
        tutor.run(**args)
    elif cmd == "review":
        from bfutures import reviewer
        reviewer.run(**args)
    elif cmd == "window":
        from bfutures import window
        window.run(**args)
    elif cmd == "qa":
        from bfutures import qa
        try:
            qa.prepare(args["files"])
        except ValueError as err:
            raise SystemExit(f"Error: {err}")
    elif cmd == "eval":
        from bfutures import evaluate
        evaluate.run(args["test_file"], args["model"], not args["no_rag"], args["tag"])
    else:
        from bfutures import problems
        if action == "list":
            for item in problems.load():
                print(item["id"], f"{item['status']:10}", item["title"])
        elif action == "add":
            print(problems.add(**args))
        else:
            problems.update(args.pop("id"), **args)


if __name__ == "__main__":
    main()
