"""IAST text units shared by every method and scanner.

Ported from the project scripts, logic unchanged:
  * `iast_units`, `script_units`, `line_units`, `stream_of`, `shuffled_stream`:
    an earlier scanner script. Visarga is dropped so that
    sandhi (namaḥ / namaś / namo) does not hide a match.
  * `aksaras`: an earlier scanner script. Keeps anusvāra and visarga on the syllable.
  * `tokenize`: an earlier scanner script.

Input convention used across the toolkit: a text is either a plain string, or a list of
(line_number, line_text) pairs. `as_lines` converts a string to that list (1-based).
"""
from __future__ import annotations

import random
import re
import unicodedata
from typing import Iterable, List, Sequence, Tuple, Union

Lines = List[Tuple[int, str]]
TextLike = Union[str, Sequence[Tuple[int, str]]]

VOW = ["ai", "au", "a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "e", "o"]
CONS = ["kh", "gh", "ch", "jh", "ṭh", "ḍh", "th", "dh", "ph", "bh",
        "k", "g", "ṅ", "c", "j", "ñ", "ṭ", "ḍ", "ṇ", "t", "d", "n", "p", "b", "m",
        "y", "r", "l", "v", "ś", "ṣ", "s", "h", "ḻ"]
CONS_SORTED = sorted(CONS, key=len, reverse=True)
VOW_SORTED = sorted(VOW, key=len, reverse=True)
NORM = str.maketrans({"ṁ": "ṃ", "ï": "i", "ü": "u", "ĕ": "e", "ŏ": "o", "ê": "e", "ô": "o"})
LATIN_RE = re.compile(r"[a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ]")
VIRAMA_JOIN = {"्"}   # Devanagari virama: conjunct continues
PULLI_END = {"்"}     # Tamil pulli: pure consonant, unit ends


def as_lines(text: TextLike) -> Lines:
    """Return a list of (line_number, line_text). Strings are split on newlines (1-based)."""
    if isinstance(text, str):
        return [(i, t) for i, t in enumerate(text.splitlines(), 1)]
    return [(int(ln), str(t)) for ln, t in text]


def read_lines(path, bs=None, be=None):
    """Read a UTF-8 file as (line_number, text) pairs, optionally limited to lines bs..be.
    Returns None if the file is missing."""
    out = []
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for ln, raw in enumerate(fh, 1):
                if bs and ln < bs:
                    continue
                if be and ln > be:
                    break
                out.append((ln, raw.rstrip("\n")))
    except (FileNotFoundError, IsADirectoryError):
        return None
    return out


def iast_units(s: str) -> List[str]:
    """IAST syllables (C*)V(ṃ)?, visarga dropped, spaces ignored."""
    s = re.sub(r"[^a-zāīūṛṝḷḹṅñṭḍṇśṣḻṃḥ]", "", s.lower().translate(NORM))
    out, i, cur, n = [], 0, "", len(s)
    while i < n:
        c = next((c for c in CONS_SORTED if s.startswith(c, i)), None)
        if c:
            cur += c; i += len(c); continue
        v = next((v for v in VOW_SORTED if s.startswith(v, i)), None)
        if v:
            cur += v; i += len(v)
            if i < n and s[i] == "ṃ":
                cur += "ṃ"; i += 1
            elif i < n and s[i] == "ḥ":
                i += 1                     # visarga dropped (sandhi-proof)
            out.append(cur); cur = ""
            continue
        i += 1                              # stray ṃ/ḥ/apostrophe
    if cur:
        out.append(cur)
    return out


def script_units(s: str) -> List[str]:
    """Units for non-Latin scripts (Devanagari, Tamil): base letter plus combining marks."""
    out, cur, join = [], "", False
    for ch in s:
        cat = unicodedata.category(ch)
        if cat in ("Mn", "Mc"):
            if cur:
                cur += ch
                if ch in VIRAMA_JOIN:
                    join = True
                elif ch in PULLI_END:
                    out.append(cur); cur = ""; join = False
            continue
        if cat.startswith("L"):
            if cur and not join:
                out.append(cur); cur = ""
            cur += ch; join = False
        else:
            if cur:
                out.append(cur); cur = ""; join = False
    if cur:
        out.append(cur)
    return out


def line_units(line: str) -> List[str]:
    """Syllable units of one line, choosing IAST or script segmentation by majority."""
    latin = len(LATIN_RE.findall(line.lower()))
    other = sum(1 for ch in line if ord(ch) > 0x900 and unicodedata.category(ch).startswith("L"))
    if latin == 0 and other == 0:
        return []
    return iast_units(line) if latin >= other else script_units(line)


def stream_of(lines: Iterable[Tuple[int, str]]):
    """lines: (lineno, text) pairs -> (units, linenos)."""
    U, L = [], []
    for ln, t in lines:
        us = line_units(t)
        U.extend(us); L.extend([ln] * len(us))
    return U, L


def shuffled_stream(lines: Iterable[Tuple[int, str]], rng: random.Random):
    """Null model: shuffle each line's syllables in place."""
    U, L = [], []
    for ln, t in lines:
        us = line_units(t)
        rng.shuffle(us)
        U.extend(us); L.extend([ln] * len(us))
    return U, L


_T_VOW = ['ai', 'au', 'ā', 'ī', 'ū', 'ṛ', 'ṝ', 'ḷ', 'ḹ', 'a', 'i', 'u', 'e', 'o']
_T_CONS = ['kṣ', 'ṭh', 'ḍh', 'th', 'dh', 'ph', 'bh', 'kh', 'gh', 'ch', 'jh', 'ṅ', 'ñ', 'ṇ', 'ś', 'ṣ',
           'k', 'g', 'c', 'j', 'ṭ', 'ḍ', 't', 'd', 'n', 'p', 'b', 'm', 'y', 'r', 'l', 'v', 's', 'h']


def aksaras(s: str) -> List[str]:
    """Split IAST into akṣaras: (C*)V(ṃ|ḥ)?, keeping anusvāra and visarga."""
    s = re.sub(r"[\s'’|.,\-]", "", s)
    toks, i = [], 0
    cur = ""

    def match(lst, pos):
        for t in sorted(lst, key=len, reverse=True):
            if s.startswith(t, pos):
                return t
        return None
    while i < len(s):
        c = match(_T_CONS, i)
        if c:
            cur += c; i += len(c); continue
        v = match(_T_VOW, i)
        if v:
            cur += v; i += len(v)
            if i < len(s) and s[i] in "ṃḥ":
                cur += s[i]; i += 1
            toks.append(cur); cur = ""
            continue
        i += 1
    if cur:
        toks.append(cur)
    return toks


def tokenize(text: str) -> List[str]:
    """Whitespace tokens of length >= 2, danda/digit/bracket noise removed (decode.py)."""
    text = re.sub(r'[|।॥/\\{}\[\]()0-9]+', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return [w.strip().lower() for w in text.split() if len(w.strip()) >= 2]
