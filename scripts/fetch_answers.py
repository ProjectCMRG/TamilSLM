"""Download the chapter answer pages (classes 6-8, maths and science, English and Tamil) for study.

Run on your own computer:  python scripts/fetch_answers.py
It reads the index page for each class and subject on samacheerguru.com, collects the chapter
links (English pages on samacheerguru.com, Tamil pages on samacheerkalviguru.com), and saves
each page's HTML under data/raw/answers/. It obeys robots.txt, waits between requests, and
skips pages already saved, so it can be stopped and run again. The pages are other people's
work: keep them private (data/raw is not published) and cite the source in papers.
"""
import re
import sys
import time
import urllib.parse
import urllib.request
import urllib.robotparser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bfutures import config

INDEX = "https://samacheerguru.com/samacheer-kalvi-{cls}th-{subject}-book-solutions/"
HOSTS = ("samacheerguru.com", "samacheerkalviguru.com")
AGENT = "Mozilla/5.0 (compatible; BuildingFuturesResearch/1.0; academic study)"
DELAY = 3.0  # seconds between requests
LINK = re.compile(r'href="(https?://[^"#]+)"')
CHAPTER = re.compile(r"samacheer-kalvi-(\d)th-(maths|science)-(?:guide-)?(?:solutions-)?(?:book-back-answers-)?(?:guide-)?term-(\d)-chapter-(\d+)")


def chapter_links(html, cls, subject):
    """Chapter-page URLs for one class and subject found in an index page: {url: (term, chapter, medium)}."""
    found = {}
    for url in LINK.findall(html):
        host = urllib.parse.urlparse(url).netloc.removeprefix("www.")
        m = CHAPTER.search(url)
        if host in HOSTS and m and int(m[1]) == cls and m[2] == subject:
            medium = "ta" if "tamil" in url.lower() or host == "samacheerkalviguru.com" else "en"
            found[url.split("?")[0]] = (int(m[3]), int(m[4]), medium)
    return found


def get(url, robots):
    if not robots[urllib.parse.urlparse(url).netloc].can_fetch(AGENT, url):
        raise PermissionError("robots.txt does not allow this page")
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read().decode("utf-8", errors="replace")


def main():
    robots = {}
    for host in HOSTS:
        rp = urllib.robotparser.RobotFileParser(f"https://{host}/robots.txt")
        rp.read()
        robots[host] = rp
    out = config.RAW / "answers"
    out.mkdir(parents=True, exist_ok=True)
    problems, saved = [], 0
    for cls in (6, 7, 8):
        for subject in ("maths", "science"):
            index = INDEX.format(cls=cls, subject=subject)
            try:
                html = get(index, robots)
            except Exception as err:  # noqa: BLE001 - report and carry on with the other pages
                problems.append(f"{index}: {err}")
                continue
            time.sleep(DELAY)
            (out / f"index-{cls}-{subject}.html").write_text(html, encoding="utf-8")
            links = chapter_links(html, cls, subject)
            print(f"class {cls} {subject}: {len(links)} chapter links", flush=True)
            for url, (term, chapter, medium) in sorted(links.items(), key=lambda kv: kv[1]):
                target = out / f"c{cls}-t{term}-{medium}-{subject}-ch{chapter}.html"
                if target.exists():
                    continue
                try:
                    target.write_text(get(url, robots), encoding="utf-8")
                    saved += 1
                    print("saved", target.name, flush=True)
                except Exception as err:  # noqa: BLE001
                    problems.append(f"{url}: {err}")
                time.sleep(DELAY)
    print(f"\nSaved {saved} new pages in {out}")
    if problems:
        print("Problems:")
        print("\n".join(problems))


if __name__ == "__main__":
    main()
