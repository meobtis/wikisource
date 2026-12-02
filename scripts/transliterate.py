#!/usr/bin/env python3
"""Write the romanised files from the converted Devanāgarī ones:

    uv run --with aksharamukha==2.3 --python 3.12 scripts/transliterate.py

Run it after format_texts.py. Each file in texts/devanagari whose language is Sanskrit or mixed and
which is Buddhist gets a counterpart in texts/romanized with the same paragraphs and verse lines,
transliterated into IAST with Aksharamukha. Dandas become "." and "..". It needs the
aksharamukha package; nothing else in this repository does.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from aksharamukha import transliterate

import format_texts
import layout
import readable

ROOT = Path(__file__).resolve().parent.parent
NOTE = ("Machine transliteration of the Devanāgarī edition, which is the authoritative text. Dandas are "
        'written . and ..; "·" separates two consonants that would otherwise read as one letter (p·h), and '
        "stands for the Devanāgarī abbreviation dot.")


def iast(line: str) -> str:
    """One line of Markdown; the escapes of the Devanāgarī file are made anew."""
    text = re.sub(r"\\(.)", r"\1", line.rstrip())
    result = transliterate.process("Devanagari", "IAST", text)
    # Aksharamukha writes "_" between consonants such as p and h; "ॱ" it leaves as it is
    kept = text.count("_")
    if result.count("_") > kept:
        result = re.sub(r"(?<=[^\W\d_])_(?=[^\W\d_]|[̀-ͯ])", "·", result)
    result = result.replace("ॱ", "·")
    return readable.escape(unicodedata.normalize("NFC", result)) + ("  " if line.endswith("  ") else "")


def romanise(source: Path) -> str:
    front, body = layout.split_file(source.read_text(encoding="utf-8"))
    title = front.get("title")
    front.set("script", "iast")
    at = next(i for i, (key, _) in enumerate(front.entries) if key == "source_scan") \
        if "source_scan" in front.keys() else len(front.entries)
    front.entries[at:at] = [
        ["transliterated_from", f' "{source.relative_to(ROOT).as_posix()}"'],
        ["transliteration", f"\n  tool: Aksharamukha 2.3\n  from: Devanagari\n  to: IAST\n  note: {NOTE}"],
    ]
    lines = body.strip("\n").split("\n")[1:]  # the first line is the title
    text = "\n".join(iast(line) if line.strip() else "" for line in lines)
    return unicodedata.normalize("NFC", f"{front.dump()}\n# {readable.escape(title)}\n{text}\n")


def main() -> None:
    written = 0
    for source in sorted((ROOT / "texts" / "devanagari").glob("*.md")):
        front, _ = layout.split_file(source.read_text(encoding="utf-8"))
        if front.get("plain") == "true":
            raise SystemExit(f"{source.name}: run scripts/format_texts.py first")
        if front.get("buddhist") in ("true", True) and front.get("language") in ("sa", "mixed"):
            (ROOT / "texts" / "romanized" / source.name).write_text(romanise(source), encoding="utf-8")
            written += 1
    format_texts.catalogue()
    print(f"wrote {written} romanised files")


if __name__ == "__main__":
    main()
