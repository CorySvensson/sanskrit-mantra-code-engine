"""Aśva-krama, knight-walk traversal (registry key: asva_krama_traversal).

Definition (registry, Yantracintāmaṇi A7.16, the dyūta-jaya yantra signed by Dāmodara): a
64-cell grid (nine lines across and nine down) holds 32 bījas written forward and backward and
again "in the order of manas and buddhi"; the reading order is the horse's move (vājinā krama).
The same figure is the turagapada-bandha of the citrakāvya catalogue (Agni Purāṇa 342.38 names
the aśvapadā gomūtrikā; Rudraṭa's Kāvyālaṃkāra gives the classical form).

Classical signature (tour-agnostic). In a turagapada verse the syllables written in the grid row
by row read the same verse again when followed along a knight's path. So a block s of R x C
syllables is a turagapada candidate if there is a knight's Hamiltonian path p_0 .. p_{N-1} over
the grid with s[p_i] == s[i] for every i. `knight_path` finds one by depth-first search with
the equality constraint (it prunes hard; a node budget bounds the cost; budget exhaustion is
reported, not counted as a hit).

D2 scanner:
  * verse-aligned blocks of exactly 32 syllables (4 x 8 and 8 x 4) and pairs of such verses
    (64 syllables, 8 x 8); verse ends are ||, ॥, a danda followed by a number, or a bare number
    (unspaced Muktabodha style). Syllables from iast.line_units (visarga dropped).
  * attestation: the census pattern plus vājikrama / vājinākrama / aśvagati.
  * null: the corpus driver's syllable shuffle within each verse block (keeps the inventory,
    breaks positions); low-inventory verses are flagged because they pass more easily.
`encode(syllables, path)` writes a verse onto a grid along a path (for controls); `decode(grid,
path)` reads a grid along a path.
Limits: a covert knight-walk that is NOT self-consistent (a second message only along the path)
needs the intended grid and path and is not detectable without them; the Yantracintāmaṇi
figure itself needs the drawn diagram. Blocks of other lengths are not tested.
"""
import re

from ..iast import as_lines, line_units
from ..scanners.attestation import census_scan
from ..scanners import sites

KEY = "asva_krama_traversal"
NAME = "Aśva-krama / Knight-walk Hamiltonian Traversal (sub-method of positional_grid)"
HAS_SCANNER = True
SHAPES = {32: ((4, 8), (8, 4)), 64: ((8, 8),)}
BUDGET = 20000
VERSE_END = re.compile(r"\|\||॥|[|।]\s*[0-9०-९]+|(?<=[^\s0-9])\s+[0-9०-९]+(?=\s|$)|//")
ATTEST_RE = re.compile(r"(vājikram|vājinākram|vājinā kram|aśvagat|aśvakram|turagapad|turagagat|hayakram)")
_MOVES = ((1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1))


def neighbours(R, C):
    nb = []
    for c in range(R * C):
        r, k = divmod(c, C)
        nb.append([(r + dr) * C + (k + dk) for dr, dk in _MOVES if 0 <= r + dr < R and 0 <= k + dk < C])
    return nb


def knight_path(s, R, C, budget=BUDGET):
    """Path p with s[p[i]] == s[i] for all i, consecutive cells a knight's move apart, or None.
    Returns (path or None, exhausted: bool)."""
    N = R * C
    if len(s) != N:
        return None, False
    nb = neighbours(R, C)
    used = [False] * N
    path = []
    nodes = [0]

    def rec(i):
        nodes[0] += 1
        if nodes[0] > budget:
            return False
        if i == N:
            return True
        cand = nb[path[-1]] if path else range(N)
        cand = [c for c in cand if not used[c] and s[c] == s[i]]
        cand.sort(key=lambda c: sum(1 for x in nb[c] if not used[x]))   # Warnsdorff order
        for c in cand:
            used[c] = True
            path.append(c)
            if rec(i + 1):
                return True
            used[c] = False
            path.pop()
        return False
    ok = rec(0)
    return (list(path) if ok else None), nodes[0] > budget


def encode(syllables, path, R, C):
    """Verse syllables placed so that row-major reading of the grid gives the verse along `path`:
    grid[path[i]] = syllables[i]. Returns the grid as a row-major list."""
    g = [None] * (R * C)
    for i, c in enumerate(path):
        g[c] = syllables[i]
    return g


def decode(grid, path):
    return [grid[c] for c in path]


def verse_blocks(lines):
    buf, start = [], None
    for ln, t in lines:
        parts = VERSE_END.split(t)
        for k, p in enumerate(parts):
            if start is None:
                start = ln
            buf.extend(line_units(re.sub(r"[0-9०-९]", "", p or "")))
            if k < len(parts) - 1:
                yield start, ln, buf
                buf, start = [], None
    if buf:
        yield start, ln, buf


def _test_block(sy):
    for R, C in SHAPES.get(len(sy), ()):
        p, ex = knight_path(sy, R, C)
        if p:
            return {"shape": f"{R}x{C}", "path": p}, False
        if ex:
            return None, True
    return None, False


def scan(text):
    lines = as_lines(text)
    out, prev = [], None
    for a, b, sy in verse_blocks(lines):
        cands = [(a, b, sy)]
        if prev and len(prev[2]) == 32 and len(sy) == 32:
            cands.append((prev[0], b, prev[2] + sy))
        for s0, s1, s in cands:
            if len(s) not in SHAPES:
                continue
            hit, ex = _test_block(s)
            if hit:
                out.append({"method": KEY, "kind": "turagapada", "line_start": s0, "line_end": s1,
                            "syllables": " ".join(s), "inventory": len(set(s)), **hit})
        prev = (a, b, sy)
    f = sites.Flat(lines)
    for p, m in sites.find(f, ATTEST_RE, False):
        out.append({"method": KEY, "kind": "attestation", "pos": p, "line_start": f.line(p),
                    "line_end": f.line(p), "match": m.group(0), "context": f.snippet(p)})
    out += [dict(h, kind="attestation_census") for h in census_scan(lines, "asva_krama", KEY)]
    return out


def block_stats(text):
    """Counts of testable blocks and budget exhaustions (sensitivity bookkeeping)."""
    n32 = n64 = ex = 0
    prev = None
    for a, b, sy in verse_blocks(as_lines(text)):
        if len(sy) == 32:
            n32 += 1
            ex += _test_block(sy)[1]
            if prev is not None and len(prev) == 32:
                n64 += 1
        prev = sy
    return {"blocks32": n32, "blocks64": n64, "exhausted32": ex}


def null_test(text, reps=3, seed=0, name=""):
    """Real turagapada block count vs the same blocks with syllables shuffled inside each block."""
    rng = sites.text_rng(seed, name)
    blocks, prev = [], None
    for a, b, sy in verse_blocks(as_lines(text)):
        if len(sy) == 32:
            blocks.append(sy)
            if prev is not None and len(prev) == 32:
                blocks.append(prev + sy)
        prev = sy
    real = sum(1 for s in blocks if _test_block(s)[0])
    null = []
    for _ in range(reps):
        k = 0
        for s in blocks:
            t = list(s)
            rng.shuffle(t)
            k += 1 if _test_block(t)[0] else 0
        null.append(k)
    return {"turagapada": {"real": real, "null": null}}


def beam_decode(grid, R, C, lm, beam=400, top=5):
    """Search knight paths over a row-major grid of syllables for the most Sanskrit-like reading.
    lm: object with .score(str) (mean log-probability per character, e.g. the Āryabhaṭa TriLM).
    Returns the `top` (score, path, reading) triples. A search aid for a known figure (such as the
    Yantracintāmaṇi dyūta-jaya grid); compare its best score with the best scores it finds on
    shuffled grids before reading anything into it."""
    N = R * C
    nb = neighbours(R, C)

    def feasible(path):
        # every unused cell must stay reachable: it needs an unused neighbour or the path end; at most
        # one unused cell may have a single access (it can only be the last cell of the path)
        used = set(path)
        end, ones = path[-1], 0
        for c in range(N):
            if c in used:
                continue
            acc = sum(1 for x in nb[c] if x not in used) + (1 if end in nb[c] else 0)
            if acc == 0:
                return False
            if acc == 1:
                ones += 1
                if ones > 1:
                    return False
        return True
    states = [((c,), grid[c]) for c in range(N)]
    for _ in range(N - 1):
        nxt = []
        for path, s in states:
            used = set(path)
            for c in nb[path[-1]]:
                if c not in used and feasible(path + (c,)):
                    nxt.append((path + (c,), s + grid[c]))
        if not nxt:
            return []
        def onward(p):   # Warnsdorff tie-break: fewer onward moves first
            u = set(p)
            return sum(1 for x in nb[p[-1]] if x not in u)
        nxt.sort(key=lambda x: (-lm.score(x[1]), onward(x[0])))
        seen, states = set(), []
        for p, s in nxt:
            key = (frozenset(p), p[-1])
            if key in seen:
                continue
            seen.add(key)
            states.append((p, s))
            if len(states) >= beam:
                break
    res = sorted(((lm.score(s), list(p), s) for p, s in states), key=lambda x: -x[0])
    return res[:top]
