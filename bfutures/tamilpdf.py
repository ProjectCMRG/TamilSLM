"""Read Samacheer Kalvi PDF pages, decoding Tamil by glyph rather than the PDF's text map.

Lines are built in drawing order, which keeps two-column pages apart. Other fonts
(English, symbols) keep the PDF's own characters, and letters the PDF gives no
character for are recovered from the glyph number or name (see recover).

The PDFs draw the correct letter shapes but their ToUnicode tables often attach the
wrong characters to them (problem log: "Tamil PDF text layer attaches wrong characters").
The TAU fonts use one fixed glyph numbering, so the table below (identified by looking
at the rendered glyphs) recovers the text. Glyphs are drawn in visual order, so vowel
signs written to the left of a consonant are then moved after it, as Unicode requires.
Type 1 copies of the fonts number their glyphs differently, but keep a name for each
glyph (for example tm_ma_halant), so those are decoded from the names. Anything that
neither method recognises keeps whatever the PDF says.
"""
import io
import re

import pymupdf
from fontTools.agl import toUnicode
from fontTools.cffLib import CFFFontSet

from .textutil import normalise


def _table():
    t = {g: chr(g + 29) for g in range(3, 36) if g not in (6, 7)}
    t.update(zip(range(36, 46), "[\\]^_₹{|}~"))
    t.update({47: "×", 48: "÷", 111: "–", 113: "‘", 114: "’",
              115: "“", 116: "”", 117: "…", 118: "—", 235: "°", 237: "•"})
    t.update(zip(range(49, 84), "ஃ அ ஆ இ ஈ உ ஊ எ ஏ ஐ ஒ ஓ ஔ க ங ச ஜ ஞ ட ண த ந ன ப ம ய ர ற ல ள ழ வ ஷ ஸ ஹ".split()))
    t.update(zip(range(84, 92), ["ா", "ி", "ீ", "ு", "ூ",
                                 "ெ", "ே", "ை"]))
    t[95] = "்"
    all_cons = "க ங ச ஜ ஞ ட ண த ந ன ப ம ய ர ற ல ள ழ வ ஷ ஸ ஹ".split()
    t.update({120 + i: c + "ி" for i, c in enumerate(all_cons)})
    t.update({142 + i: c + "ீ" for i, c in enumerate(all_cons)})
    u_cons = "க ங ச ஜ ஞ ட ண த ந ன ப ம ய ர ற ல ள ழ வ".split()
    t.update({164 + i: c + "ு" for i, c in enumerate(u_cons)})
    t.update({183 + i: c + "ூ" for i, c in enumerate(u_cons)})
    t[202] = "க்ஷ"
    pulli = "க ங ச ஞ ட ண த ந ப ம ய ர ல வ ழ ள ற ன ஸ ஹ ஷ ஜ".split()
    t.update({212 + i: c + "்" for i, c in enumerate(pulli)})
    t.update(zip(range(260, 286), "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    t.update(zip(range(286, 312), "abcdefghijklmnopqrstuvwxyz"))
    return t


GLYPHS = _table()
SLUG_DATE = re.compile(r"\d{1,2}[/-]\d{1,2}[/-]\d{4} [\d:.]+( [AP]M)?")
PRE_BASE = {"ெ", "ே", "ை"}
# left sign + right-hand glyph = one Unicode vowel sign
TWO_PART = {("ெ", "ா"): "ொ", ("ே", "ா"): "ோ"}


NAME_CONSONANTS = dict(zip(
    "k ng c j ny tt nn t n nnn p m y r rr l ll lll v ss s h".split(),
    "க ங ச ஜ ஞ ட ண த ந ன ப ம ய ர ற ல ள ழ வ ஷ ஸ ஹ".split()))
NAME_SIGNS = {"a_halant": "\u0bcd", "_halant": "\u0bcd", "_ikaar": "\u0bbf", "_iikaar": "\u0bc0",
              "_ukaar": "\u0bc1", "_uukaar": "\u0bc2"}
NAME = re.compile(r"tm_([a-z]+?)(a_halant|_halant|_ikaar|_iikaar|_ukaar|_uukaar)")


def name_to_text(name):
    """Text for a glyph name, or None if the name is not understood."""
    found = NAME.fullmatch(name)
    if found:
        base = NAME_CONSONANTS.get(found[1])
        return base + NAME_SIGNS[found[2]] if base else None
    if name.startswith("tm_") or name == ".notdef":
        return None
    return toUnicode(name) or None


def _glyph_names(doc, xref):
    """Glyph names of an embedded CFF font, in glyph-number order."""
    try:
        fonts = CFFFontSet()
        fonts.decompile(io.BytesIO(doc.extract_font(xref)[3]), None)
        return list(fonts[0].charset)
    except Exception:  # noqa: BLE001 - a damaged font only means we keep the PDF's own text
        return []


# Fonts that keep the standard Windows glyph order (glyph 3..97 = ASCII 32..126).
STANDARD_ORDER = ("Arial", "Tahoma", "Verdana", "TimesNewRoman")
CALIBRI = {415: "ti", 425: "tt"}
# SymbolMT subsets name each glyph "g<original number>". Checked against page images.
# Tall brackets are drawn in pieces: the top piece gives the bracket, the rest nothing.
SYMBOL = {"g111": "\u2192", "g113": "\u00b0", "g117": "\u00d7", "g121": "\u00f7", "g122": "\u2260",
          "g123": "\u2261", "g145": "\u2220", "g159": "\u21d2",
          "g167": "(", "g168": "", "g169": "", "g183": ")", "g184": "", "g185": "",
          "g170": "[", "g171": "", "g172": "", "g186": "]", "g187": "", "g188": ""}


# Adobe Symbol private-use codes for the pieces of tall brackets: keep the top piece only.
BRACKET_PIECES = {0xF8EB: "(", 0xF8EE: "[", 0xF8F1: "{", 0xF8F6: ")", 0xF8F9: "]", 0xF8FC: "}"}
BRACKET_PIECES.update(dict.fromkeys(
    (0xF8EC, 0xF8ED, 0xF8EF, 0xF8F0, 0xF8F2, 0xF8F3, 0xF8F4, 0xF8F7, 0xF8F8,
     0xF8FA, 0xF8FB, 0xF8FD, 0xF8FE), ""))


def recover(family, gid, name=None):
    """Text for a glyph the PDF gives no character for; U+FFFD if it cannot be known."""
    if family.startswith(STANDARD_ORDER) and 3 <= gid <= 97:
        return chr(gid + 29)
    if family.startswith("Calibri") and gid in CALIBRI:
        return CALIBRI[gid]
    if family == "SymbolMT" and name in SYMBOL:
        return SYMBOL[name]
    if family.startswith("Wingdings"):
        return ""  # decorative bullets and boxes
    return " " if gid == 3 else "\ufffd"


def join_visual(tokens):
    """tokens are glyph strings in drawing order; return logical-order text."""
    out, i = [], 0
    while i < len(tokens):
        tok = tokens[i]
        if tok in PRE_BASE and i + 1 < len(tokens) and "க" <= tokens[i + 1][:1] <= "ஹ":
            base, sign = tokens[i + 1], tok
            i += 2
            if i < len(tokens) and (sign, tokens[i]) in TWO_PART:
                sign = TWO_PART[sign, tokens[i]]
                i += 1
            out.append(base + sign)
        else:
            out.append(tok)
            i += 1
    return "".join(out)


def _spans(page):
    """Text spans with the full font name, so that each embedded copy can be told apart."""
    before = pymupdf.TOOLS.set_subset_fontnames()
    pymupdf.TOOLS.set_subset_fontnames(True)
    try:
        return page.get_texttrace()
    finally:
        pymupdf.TOOLS.set_subset_fontnames(before)


def _glyphs(page, cache):
    """Yield (text, x0, x1, y, size) for each visible glyph, in drawing order.

    Rotated text (axis labels) is returned as one piece per span, so that it is not
    split into a line per letter."""
    for span, found in _span_glyphs(page, cache):
        if abs(span["dir"][0]) < 0.99 and found:
            yield "".join(g[0] for g in found), found[0][1], found[0][1] + span["size"], found[0][3], span["size"]
        else:
            yield from found


def _span_glyphs(page, cache):
    area, seen = page.rect, set()
    renumbered = {f[3]: f[0] for f in page.get_fonts(full=True) if f[2] == "Type1"}

    def names_of(xref):
        if ("names", xref) not in cache:
            cache["names", xref] = _glyph_names(page.parent, xref)
        return cache["names", xref]

    for span in _spans(page):
        family = span["font"].split("+")[-1]
        tau, table = family.startswith("TAU-"), None
        if tau and span["font"] in renumbered:
            xref = renumbered[span["font"]]
            if xref not in cache:
                names = enumerate(names_of(xref))
                cache[xref] = {i: t for i, n in names if (t := name_to_text(n))}
            table = cache[xref]
        elif tau:
            table = GLYPHS
        groups, found = [], []
        for char in span["chars"]:
            if char[1] != -1 or not groups:
                groups.append([char])
            else:
                groups[-1].append(char)  # extra characters mapped to the same glyph
        for group in groups:
            code, gid, (x, y), _ = group[0]
            if table and gid in table:
                text = table[gid]
            else:
                text = "".join(chr(c[0]) for c in group)
                if not tau and code == 0xFFFD:
                    names = names_of(renumbered[span["font"]]) if span["font"] in renumbered else []
                    text = recover(family, gid, names[gid] if 0 <= gid < len(names) else None)
                if "Symbol" in family:
                    text = text.translate(BRACKET_PIECES)
                if family.startswith("Rupee"):
                    text = text.replace("`", "₹")
            x1 = max(c[3][2] for c in group)
            key = (round(x), round(y), text)
            if key in seen or not (area.x0 <= x <= area.x1 and area.y0 <= y <= area.y1):
                continue
            seen.add(key)
            found.append((text, x, x1, y, span["size"]))
        yield span, found


def page_text(page, cache=None):
    """Text of one page. Pass the same dict for every page of a book to reuse font data."""
    lines, tokens, last = [], [], None

    def flush():
        line = " ".join(join_visual(tokens).split())
        if line and ".indd" not in line and not SLUG_DATE.fullmatch(line):  # printer's marks
            lines.append(line)
        tokens.clear()

    for text, x0, x1, y, size in _glyphs(page, {} if cache is None else cache):
        if last:
            end, base, prev_size = last
            big = max(size, prev_size)
            if abs(y - base) > 0.5 * big or x0 < end - big or x0 - end > 4 * big:
                flush()
            elif x0 - end > 0.18 * big and text.strip() and tokens and tokens[-1].strip():
                tokens.append(" ")
        tokens.append(text)
        last = (x1, y, size)
    flush()
    return normalise(re.sub("[\u0000-\u0008\u000b-\u001f]", "", "\n".join(lines)))
