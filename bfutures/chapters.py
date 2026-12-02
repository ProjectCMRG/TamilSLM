"""Chapter (unit) number of each PDF page, guessed from section numbers such as '2.3 Area' or
'Example 2.19'. The PDFs have no bookmarks (problem P-021). The most common leading number on
a page wins; a page with none keeps the previous page's chapter, and pages before the first
numbered heading get None. Checked on 32 pages whose chapter was read from the contents page."""
import re
from collections import Counter

from . import config

SECTION = re.compile(r"(?<![\d.])(\d{1,2})\.(\d{1,2})(?:\.\d{1,2})?\.?\s+(?=[A-Z\u0b80-\u0bff])")
EXAMPLE = re.compile(r"(?:Example|\u0b8e\u0b9f\u0bc1\u0ba4\u0bcd\u0ba4\u0bc1\u0b95\u0bcd\u0b95\u0bbe\u0b9f\u0bcd\u0b9f\u0bc1)\s+(\d{1,2})\.\d{1,2}")


def chapters(pages):
    """pages: list of {'page': n, 'text': ...}. Returns {page number: chapter or None}."""
    out, current = {}, None
    for page in pages:
        found = Counter(int(m.group(1)) for m in SECTION.finditer(page["text"]))
        found.update(int(m.group(1)) for m in EXAMPLE.finditer(page["text"]))
        if found:
            current = found.most_common(1)[0][0]
        out[page["page"]] = current
    return out


def for_book(book_id):
    return chapters(config.read_jsonl(config.INTERIM / f"{book_id}.jsonl"))
