"""Citrabandha, figure path-binding (registry key: citrabandha_traversal).

Definition: Agni Purāṇa 342 (GRETIL e-text) lists the bandha figures (gomūtrikā,
sarvatobhadra, the wheel, the lotus and others); a 32-syllable verse is laid out on a grid and
read along a path. Ardhabhrama ("half rotation"), 342.36-40: in the 4 x 8 layout the first
4 x 4 half reads the same down the columns as across the rows.

Ported unchanged:
  * `verses`, `citra_sig` (gomūtrikā and sarvatobhadra signatures) from
    an earlier scanner script (M4);
  * `ardha` from an earlier scanner script.
Signatures are machine-checkable constraints only. Figures that need a printed diagram
(wheel, lotus, the weapon figures) are not covered. No encode is defined (composing such a
verse is a poet's task); `decode` returns the grid rows of a 32-syllable verse.
"""
import re

from ..iast import as_lines, line_units
from ..scanners.attestation import attest_scan

KEY = "citrabandha_traversal"
NAME = "Citrabandha (figure path-binding)"
HAS_SCANNER = True
encode = None

VERSE_END = re.compile(r"\|\||॥")


def verses(lines):
    buf, start = [], None
    for ln, t in lines:
        parts = VERSE_END.split(t)
        for k, p in enumerate(parts):
            if start is None:
                start = ln
            buf.extend(line_units(re.sub(r"[0-9०-९]", "", p)))
            if k < len(parts) - 1:
                yield start, ln, buf
                buf, start = [], None


def citra_sig(sy):
    if len(sy) != 32:
        return None
    P = [sy[8 * r:8 * r + 8] for r in range(4)]
    out = []
    pal = all(p == p[::-1] for p in P)
    sym = all(P[i][j] == P[j][i] for i in range(4) for j in range(4))
    if pal and sym:
        out.append("sarvatobhadra")
    for a, b in ((0, 1), (2, 3)):
        for par in (0, 1):
            eq = all(P[a][j] == P[b][j] for j in range(par, 8, 2))
            ne = sum(P[a][j] != P[b][j] for j in range(1 - par, 8, 2))
            if eq and ne >= 3:
                out.append("gomutrika")
                break
        else:
            continue
        break
    return out or None


def citrabandha(lines, rng=None):
    hits = []
    for ls, le, sy in verses(lines):
        if rng is not None:
            sy = sy[:]; rng.shuffle(sy)
        sig = citra_sig(sy)
        if sig:
            hits.append({"m": "citrabandha", "kind": "+".join(sig), "verse": " ".join(sy),
                         "line_start": ls, "line_end": le})
    return hits

def ardha(sy, k=4):
    if len(sy) != 32: return False
    P = [sy[8*r:8*r+8] for r in range(4)]
    if len({x for row in P for x in row}) < 6: return False      # refrain / repeated-syllable filler
    return all(P[i][j] == P[j][i] for i in range(4) for j in range(4))


def decode(syllables):
    """A 32-syllable verse -> its 4 rows of 8 (the layout every signature reads)."""
    sy = list(syllables)
    if len(sy) != 32:
        raise ValueError("citrabandha layouts here need exactly 32 syllables")
    return [sy[8 * r:8 * r + 8] for r in range(4)]


def scan(text, rng=None, with_attestation=False):
    """Verse-level signatures (gomūtrikā, sarvatobhadra, ardhabhrama). Verses end at || or ॥.
    `rng` shuffles each verse's syllables first (the null model of the project scanners)."""
    lines = as_lines(text)
    hits = []
    for ls, le, sy in verses(lines):
        if rng is not None:
            sy = sy[:]; rng.shuffle(sy)
        kinds = list(citra_sig(sy) or [])
        if ardha(sy) and "sarvatobhadra" not in kinds:
            kinds.append("ardhabhrama")
        if kinds:
            hits.append({"method": KEY, "kind": "+".join(kinds), "verse": " ".join(sy),
                         "line_start": ls, "line_end": le})
    if with_attestation:
        hits += attest_scan(lines, kinds={"citrabandha"}, method_key=KEY)
    return hits
