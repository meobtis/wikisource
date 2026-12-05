#!/usr/bin/env python3
"""Rewrite the manuscript transcriptions as readable Markdown: python3 scripts/format_texts.py

Files still in the as-transcribed layout (front matter "plain: true") are converted in place;
converted files are left as they are. The transcriptions follow the manuscripts line by line: the
lines are joined into paragraphs and each numbered verse is set apart. Page markers, bare leaf
numbers and the machine translations that follow the manuscript text on a page are removed, and
signs that the transcription typed in the wrong way are put right (normalise). data/front.tsv holds
front matter that was assessed later. Only the Devanāgarī files are converted here; the romanised
files are then written from them by scripts/transliterate.py. CATALOG.md is rewritten from the
files' front matter.
"""

from __future__ import annotations

import re
import statistics
from pathlib import Path

import layout
import readable

ROOT = Path(__file__).resolve().parent.parent

DIGIT = r"[\d०-९]"
PAGE = re.compile(r"<!--\s*page [^>]*-->")
# A bare leaf number: a line of one to three figures at the head or foot of a block.
LEAF = re.compile(rf"^{DIGIT}{{1,3}}$")
LISTS = {"an-12"}  # lists of numbered recipes, where a figure on its own line belongs to the list
# The modern Nepali (and English) translations that some transcriptions carry after the manuscript text.
NEPALI = re.compile(
    r"हरू|छन्(?![\u0900-\u0963])|हुन्छ|गर्छ|गर्नु|गर्दछ|गर्न |तपाईं|तिमी|हुनुहुन्छ|भएको|भएका|थियो|गरेको|गरेर|"
    r"लाई(?![\u0900-\u0963])|मेरो|पर्छ|गरिन्छ|को लागि|रहेको|त्यो|उहाँ|नेछ| छ।|तर ")
ENGLISH = re.compile(r"\b(?:the|of|and|is|to)\b", re.I)
LABEL = re.compile(r"^\s*(?:Translation\s*/?\s*)?(?:अनुवाद|Translated|Translation)\s*[-:|।॥]*\s*$")
# The files whose transcriptions still carried machine translations, each checked by hand.
TRANSLATED = {f"an-{n}" for n in (46, 73, 74, 87, 88, 90, 91, 92, 93, 94, 98, 99, 100)}
# Translations that the rules above cannot tell from the text: a block that begins with these words.
ALSO_TRANSLATED = {"an-88": "मुख्यतया म देवताहरूको", "an-90": "वा इनारपा समाचाल कना",
                   "an-91": "ऽ ॐ नमो लोकशान्ताय"}
# A page whose first line, beginning with these words, finishes the last line of the page before.
CONTINUES = {"an-88": "तं ॥ डाक"}

# Leaves that stand in the scan where they cannot belong, by page: they are set before the first page. In an-94 page 2
# is a whole leaf of two dhāraṇīs (Vairocana, Akṣobhya) with its closing ornament; page 1 breaks off inside a word
# ("बोधिसत्वे") that page 3 completes ("न महा सत्वेन").
STRAY_LEAVES = {"an-94": (2,)}

DANDA = r"(?:॥|।।|\|\||\.\.(?!\.)|।|\||(?<=\s)\.(?=\s|$))"
DOUBLE = r"(?:॥|।।|\|\||(?<!\.)\.\.(?!\.))"
SECTION = r"(?:॥\s॥|।।\s।।|\.\.\s\.\.)"
VERSE_END = re.compile(rf"{DOUBLE}\s*{DIGIT}+\s*{DOUBLE}")


def normalise(text: str) -> str:
    """Signs that the transcription typed in a way that is not Devanāgarī spelling."""
    for wrong, right in (("\u093e\u0947", "\u094b"), ("\u093e\u0948", "\u094c"),  # ा+े = ो, ा+ै = ौ
                         ("\u0905\u093e", "\u0906")):  # अ+ा = आ
        text = text.replace(wrong, right)
    text = re.sub("\u0902?\u093a\u0902?", "\u0902", text)  # U+093A typed for the anusvara
    text = re.sub("\u094d+(?=[\u093e-\u094c])", "", text)  # a virāma before a vowel sign
    text = re.sub("(?<=[\u093e-\u094c])\u094d+", "", text)  # or after one
    text = re.sub("\u094d{2,}", "\u094d", text)
    return re.sub("([\u093e-\u094c])\\1", r"\1", text)  # the same vowel sign twice


def is_translation(block: list[str]) -> bool:
    """Whether a block that follows the manuscript text on its page is a translation of it."""
    text = " " + " ".join(block) + " "
    return len(NEPALI.findall(text)) >= 2 or len(ENGLISH.findall(text)) >= 4


def without_translations(pages: list, lines: list[str]) -> list[list[int]]:
    """Take the translations out of the pages and return them. On a page the manuscript text comes
    first; its translation follows, after a label or as a block of its own: one that reads as modern
    Nepali or English, or is written as one or two long lines (a poor rendering of a Newar text
    often keeps too many of its words to read as either)."""
    removed = []
    for p, page in enumerate(pages):
        kept, labelled = [], False
        for i, block in enumerate(page):
            texts = [lines[n] for n in block]
            label = next((k for k, text in enumerate(texts) if LABEL.match(text)), None)
            if labelled:
                removed.append(block)
            elif label is not None:
                labelled = True
                removed.append(block[label:])
                if label:
                    kept.append(block[:label])
            elif i and (is_translation(texts) or (len(block) <= 2 and sum(map(len, texts)) / len(block) > 150)):
                removed.append(block)
            else:
                kept.append(block)
        pages[p] = kept
    pages[:] = [page for page in pages if page]
    return removed


def structure(body: str, name: str) -> dict:
    """What the Devanāgarī lines are: blocks by page, leaf numbers and translations."""
    lines = body.split("\n")
    pages, blocks, block = [], [], []

    def close_block():
        nonlocal block
        if block:
            blocks.append(block)
        block = []

    for number, line in enumerate(lines):
        if PAGE.match(line.strip()):
            close_block()
            if blocks:
                pages.append(blocks)
            blocks = []
        elif not line.strip():
            close_block()
        elif not line.startswith("# "):
            block.append(number)
    close_block()
    if blocks:
        pages.append(blocks)
    leaves = set()
    if name not in LISTS:
        for page in pages:
            for numbers in page:
                for at in (numbers[0], numbers[-1]):
                    if LEAF.match(lines[at].strip()):
                        leaves.add(at)
    pages = [[[n for n in b if n not in leaves] for b in page] for page in pages]
    pages = [[b for b in page if b] for page in pages]
    pages = [page for page in pages if page]
    removed = without_translations(pages, lines) if name in TRANSLATED else []
    if name in ALSO_TRANSLATED:
        for page in pages:
            for block in [b for b in page if lines[b[0]].startswith(ALSO_TRANSLATED[name])]:
                removed.append(block)
                page.remove(block)
        pages = [page for page in pages if page]
    translated = set()
    for page in pages:
        after_label = False
        for i, b in enumerate(page):
            texts = [lines[n] for n in b]
            label = any(LABEL.match(t) for t in texts)
            if label or after_label or (i and is_translation(texts)):
                translated.add(b[0])
            after_label = label and len(b) == 1
    lengths = [len(lines[n]) for page in pages for b in page for n in b]
    full = 0.65 * statistics.median(lengths) if lengths else 0
    # Manuscript text runs on across a page break: a full last line is continued by a full first line.
    groups: list[list[int]] = []
    previous = None
    for page in pages:
        for i, b in enumerate(page):
            # A long stretch is not cut at a page end, which may fall inside a word: sentences()
            # breaks it at a danda.
            if i == 0 and previous and previous[0] not in translated and b[0] not in translated and (
                    len(lines[previous[-1]].strip()) >= full and len(lines[b[0]].strip()) >= full
                    or name in CONTINUES and lines[b[0]].startswith(CONTINUES[name])):
                groups[-1].extend(b)
            else:
                groups.append(list(b))
            previous = b
    return {"leaves": leaves, "groups": groups, "translated": translated, "removed": removed, "lines": len(lines)}


def sentences(text: str) -> list[str]:
    """Long prose broken after a sentence; the romanised files write dandas as full stops."""
    # Each full stop that is a danda is followed by a danda for the splitting, then restored.
    swapped = re.sub(r"(?<!\.)\.\.(?!\.)", "\ue100॥", text)
    swapped = re.sub(r"(?<=\s)\.(?=\s|$)", "\ue101।", swapped)
    pieces = [p.replace("\ue100॥", "..").replace("\ue101।", ".") for p in readable.paragraphs(swapped)]
    return [q for p in pieces for q in at_section_marks(p)]


def at_section_marks(text: str) -> list[str]:
    """Where a scribe writes no space after a danda, a long paragraph can still be broken after the
    doubled sign "॥ ॥" that closes a section."""
    if len(text) <= 2 * readable.PARAGRAPH_LIMIT:
        return [text]
    result, current = [], ""
    parts = re.split(rf"({SECTION}(?!\s*[॥।.|]))", text)
    for piece in ("".join(parts[i:i + 2]) for i in range(0, len(parts), 2)):
        current += piece
        if len(current) >= readable.PARAGRAPH_TARGET:
            result.append(current.strip())
            current = ""
    if current.strip():
        result.append(current.strip())
    return result


def pada_lines(segment: str) -> list[str] | None:
    """The lines of a verse, where its dandas divide it into two to four lines of like size."""
    end = list(VERSE_END.finditer(segment))
    if not end:
        return None
    body, close = segment[:end[-1].start()].strip(), segment[end[-1].start():].strip()
    # a figure that follows a danda stays on its line
    parts = re.split(rf"({DANDA}(?:\s*{DIGIT}+(?!\S)(?:\s*{DANDA})*)?)", body)
    result = ["".join(parts[i:i + 2]).strip() for i in range(0, len(parts), 2)]
    result = [r for r in result if r]
    if not result:
        return None
    result[-1] = f"{result[-1]} {close}"
    if 2 <= len(result) <= 4 and all(14 <= len(r) <= 80 for r in result):
        return result
    return None


def blocks_for(text: str, log) -> list:
    """A joined paragraph with each numbered verse set apart."""
    segments, start = [], 0
    for match in VERSE_END.finditer(text):
        end = match.end()
        # closing dandas, and the sign read as "६" that ends a song, stay with the verse
        extra = re.match(rf"(?:\s*६\s*{DOUBLE}|\s*{DOUBLE}(?!\s*{DIGIT}))+", text[end:])
        if extra:
            end += extra.end()
        segments.append(text[start:end].strip())
        start = end
    if text[start:].strip():
        segments.append(text[start:].strip())
    out = []
    for segment in segments:
        lines = pada_lines(segment)
        if lines:
            out.append(layout.verse(lines))
            log.counts["verses set in lines"] += 1
        else:
            out.extend(layout.para(p) for p in sentences(segment))
    return out


def join_numbers(lines: list[str]) -> list[str]:
    """A verse number divided between two lines ("॥ ३" and "४ ॥") is one number."""
    result: list[str] = []
    for line in lines:
        if result and re.search(r"(?:॥|।।)\s*[०-९]+$", result[-1]) and re.match(r"[०-९]+\s*(?:॥|।।)", line):
            result[-1] += line
        else:
            result.append(line)
    return result


def number_of(path) -> str:
    return re.match(r"an-\d+", path.stem)[0]


def assessed(name: str):
    """The rows of data/front.tsv for a file."""
    for row in (ROOT / "data" / "front.tsv").read_text(encoding="utf-8").split("\n")[1:]:
        if row and row.split("\t")[0] == name:
            yield row.split("\t")[1:]


def apart(groups: list, lines: list, count: int) -> list:
    """The groups of lines, none running on from the ``count`` leaves moved to the head into the text after them."""
    starts = [n for n, line in enumerate(lines) if PAGE.match(line.strip())]
    first = starts[count]  # the marker of the first page that was not moved
    return [part for group in groups for part in ([n for n in group if n < first], [n for n in group if n > first])
            if part]


def stray_first(body: str, pages: tuple) -> str:
    """The transcription with the given pages moved before its first page."""
    parts = re.split(r"(?m)^(?=<!--\s*page )", body)
    moved = [part for part in parts if any(re.match(rf"<!--\s*page {n}\s*-->", part) for n in pages)]
    if len(moved) != len(pages):
        raise ValueError(f"pages {pages} not found")
    rest = [part for part in parts[1:] if part not in moved]
    return "".join([parts[0]] + [part.rstrip("\n") + "\n\n" for part in moved + rest]).rstrip("\n")


def convert(path, front, body, log) -> str:
    body = normalise(body.rstrip("\n"))
    if number_of(path) in STRAY_LEAVES:
        body = stray_first(body, STRAY_LEAVES[number_of(path)])
    for key, value in assessed(path.stem):
        typed = value == "true" if key == "buddhist" else int(value) if key == "pages" else value
        front.set(key, typed, after="language")
    plan = structure(body, number_of(path))
    lines = body.split("\n")
    for line in lines:
        for match in PAGE.findall(line):
            log.remove("page markers", match.strip("<!->"))
    for number in sorted(plan["leaves"]):
        log.remove("bare leaf numbers", lines[number])
    for block in plan["removed"]:
        log.remove("machine translation blocks", "\n".join(lines[n] for n in block))
    if plan["removed"]:
        total = int(front.get("machine_translations_removed") or 0) + len(plan["removed"])
        front.set("machine_translations_removed", total, after="buddhist")
    groups = plan["groups"]
    if number_of(path) in STRAY_LEAVES:
        groups = apart(groups, lines, len(STRAY_LEAVES[number_of(path)]))
    blocks = []
    for group in groups:
        text = layout.join(join_numbers([PAGE.sub("", lines[n]).strip() for n in group]), log)
        if text:
            blocks.extend(blocks_for(text, log))
    front.remove("plain")
    front.set("script", "deva")
    if front.get("source_url") is None:
        front.set("source_url", front.get("wikisource_index"), after="wikisource_index")
    return layout.document(front, readable.escape(front.get("title")), blocks)


def catalogue():
    rows = []
    for path in sorted(ROOT.glob("texts/*/*.md"), key=lambda p: (p.name, p.parent.name)):
        front, _ = layout.split_file(path.read_text(encoding="utf-8"))
        relative = path.relative_to(ROOT).as_posix()
        label = path.name + (" (IAST)" if path.parent.name == "romanized" else "")
        rows.append(f"| {front.get('title')} | {front.get('language')} | {front.get('buddhist')} | "
                    f"{front.get('pages')} | [{label}]({relative}) |")
    head = "# Catalogue\n\n| Title | Language | Buddhist | Pages | File |\n|---|---|---|---|---|\n"
    (ROOT / "CATALOG.md").write_text(head + "\n".join(rows) + "\n", encoding="utf-8")


if __name__ == "__main__":
    needs = lambda front, body: front.get("plain") == "true"
    layout.run(convert, needs, "texts/devanagari/*.md")
    catalogue()
