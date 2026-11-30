"""Engine L5 carrier 3: ACROSTIC. The payload syllables are the first akṣara of each pāda (4 per śloka).
Traditional instance of the device: the Gāyatrī Rāmāyaṇa reading (one Gāyatrī syllable opens every thousandth verse).
Vocabulary: real inflected forms (DCS un-sandhied words of the Mahābhārata / Rāmāyaṇa), so the cover reads as
ordinary epic diction; words are joined with the P4 sandhi engine and the verse must pass the śloka rule.
  compose_acrostic(sylls)   sylls = up to 4 akṣaras (IAST); returns (printed lines, word lines) or None
  read_acrostic(lines)      first akṣara of each pāda of the printed verse
"""
import collections, functools, random
from . import generator as Gen, grammar as G, phon as P
from . import data as _data

@functools.lru_cache(None)
def vocab():
    """the carriers' vocabulary: the 4,000 commonest DCS un-sandhied forms of the first 20,000 Mahābhārata /
    Rāmāyaṇa sentences, kept if 1-5 syllables (data/dcs_epic_vocab_4000.csv; rebuild from a DCS checkout with
    vocab_from_dcs())."""
    return list(_data.epic_vocabulary())

def vocab_from_dcs(n_sent=20000, top=4000):
    from .corpora import sentences
    c = collections.Counter()
    for _, words in sentences(n_sent):
        c.update(w for w in words if w.isalpha() or all(ch.isalpha() for ch in w))
    return [w for w, _ in c.most_common(top) if 1 <= Gen.nsyl(w) <= 5]

def nucleus(ak):
    """consonant(s) + vowel of an akṣara; a following ṃ / ḥ / closing consonant is ignored (the acrostic is read by its onset)."""
    if not ak: return ""
    cons, vow, _ = P.aksara_parts(ak)
    return "".join(cons) + (vow or "")

def first_aksara(w):
    a = P.aksaras(w); return nucleus(a[0]) if a else ""

def compose_acrostic(sylls, seed=0, max_nodes=40000):
    V = vocab(); rnd = random.Random(seed)
    by_first = collections.defaultdict(list)
    for w in V: by_first[first_aksara(w)].append(w)
    sylls = [nucleus(x) for x in sylls] + [None] * (4 - len(sylls))
    nodes = [0]
    def pada_firsts(half):
        flat = Gen._flat(Gen.surface(half)); txt = [a for line in G.weights(Gen.surface(half)) for a, _ in line]
        return txt
    def dfs(half, halves):
        nodes[0] += 1
        if nodes[0] > max_nodes: return None
        n = Gen.syl_count(half)
        if n == 16:
            if not Gen.half_ok(half): return None
            halves = halves + [half]
            return halves if len(halves) == 2 else dfs([], halves)
        h = len(halves)
        need = sylls[2 * h] if n == 0 else (sylls[2 * h + 1] if n == 8 else None)
        pool = by_first.get(need, []) if need else V
        opts = rnd.sample(pool, min(len(pool), 12)) if pool else []
        for w in opts:
            nh = half + [w]; n2 = Gen.syl_count(nh)
            if n2 > 16 or (n < 8 < n2): continue
            if not Gen.prefix_ok(list(Gen._flat(Gen.surface(nh)))): continue
            if need:
                aks = pada_firsts(nh)
                if nucleus(aks[n]) != need: continue   # sandhi with the previous word must not change the opening syllable
            r = dfs(nh, halves)
            if r: return r
        return None
    res = dfs([], [])
    if not res: return None
    return [Gen.surface(h) for h in res], [" ".join(h) for h in res]

def read_acrostic(lines):
    out = []
    for ln in lines:
        aks = [a for line in G.weights(ln) for a, _ in line]
        if len(aks) == 16: out += [nucleus(aks[0]), nucleus(aks[8])]
    return out

# ---- carrier 4: KAṬAPAYĀDI. The payload digits are the kaṭapayādi values of the verse's first N akṣaras, read from
# the PRINTED (sandhi-joined) text: consonant -> digit (ka 1 ... ña 0, ṭa 1 ... na 0, pa 1 ... ma 5, ya 1 ... ha 8),
# a bare vowel = 0; in a cluster the last consonant counts. Sandhi can change the digit (t 6 -> d 8 by voicing),
# so the composer checks digits after joining. Classical use: dates and constants in astronomy and colophons.
def kata_digits(text, n=None):
    from . import methods as M
    k = M.REG["katapayadi"]
    aks = [a for line in G.weights(text) for a, _ in line]
    ds = [k.digit(a) for a in aks]
    return ds[:n] if n else ds

@functools.lru_cache(None)
def word_digits():
    return {w: kata_digits(w) for w in vocab()}

def compose_katapayadi(digits, seed=0, max_nodes=40000):
    digits = [int(d) for d in str(digits)]
    V = vocab(); rnd = random.Random(seed); nodes = [0]
    WD = word_digits()
    def ok_prefix(nh):
        ds = kata_digits(Gen.surface(nh))
        m = min(len(ds) - 1, len(digits))   # the last akṣara may still change with the next word
        return all(ds[j] == digits[j] for j in range(m))
    def dfs(half, halves):
        nodes[0] += 1
        if nodes[0] > max_nodes: return None
        n = Gen.syl_count(half)
        if n == 16:
            if not Gen.half_ok(half): return None
            if not halves and len(digits) > 16: pass
            halves = halves + [half]
            if len(halves) == 1 and len(digits) <= 16 and kata_digits(Gen.surface(half))[:len(digits)] != digits: return None
            return halves if len(halves) == 2 else dfs([], halves)
        if not halves and n < len(digits):
            # words whose own digits fit the payload from this offset (the final akṣara is left free: sandhi may move it)
            need = digits[n:]
            fit = [w for w in V if all(a == b for a, b in zip(WD[w][:-1], need))]
            opts = rnd.sample(fit, min(len(fit), 25))
        else:
            opts = rnd.sample(V, 40)
        for w in opts:
            nh = half + [w]; n2 = Gen.syl_count(nh)
            if n2 > 16 or (n < 8 < n2): continue
            if not Gen.prefix_ok(list(Gen._flat(Gen.surface(nh)))): continue
            if not halves and not ok_prefix(nh): continue
            r = dfs(nh, halves)
            if r: return r
        return None
    res = dfs([], [])
    if not res: return None
    return [Gen.surface(h) for h in res], [" ".join(h) for h in res]

def read_katapayadi(lines, n):
    return "".join(map(str, kata_digits(lines[0], n)))

# ---- carrier 5: INTERLEAVE (verse-scale vidarbha). Payload syllables at akṣara positions start, start+step, ...
# across the 32 akṣaras of the printed śloka; the key is (start, step). Checked after sandhi.
def compose_interleave(sylls, start=2, step=5, seed=0, max_nodes=40000):
    need = {start + i * step: nucleus(s) for i, s in enumerate(sylls)}
    if max(need) > 31: return None
    V = vocab(); rnd = random.Random(seed); nodes = [0]; POOLS = {}
    def aks_of(half): return [nucleus(a) for line in G.weights(Gen.surface(half)) for a, _ in line]
    def ok(half, off, final=False):
        A_ = aks_of(half); m = len(A_) if final else len(A_) - 1
        return all(need[p] == A_[p - off] for p in need if off <= p < off + m)
    def dfs(half, halves):
        nodes[0] += 1
        if nodes[0] > max_nodes: return None
        n = Gen.syl_count(half); off = 16 * len(halves)
        if n == 16:
            if not Gen.half_ok(half) or not ok(half, off, final=True): return None
            halves = halves + [half]
            return halves if len(halves) == 2 else dfs([], halves)
        nxt = off + n
        WN = word_nuclei()
        # pre-filter on the word's own syllables (all but its last, which sandhi may change)
        def fits(w):
            a = WN[w]
            return all(need.get(nxt + j) in (None, a[j]) for j in range(len(a) - 1)) and (need.get(nxt) in (None, a[0]))
        if nxt not in POOLS:
            target = need.get(nxt)
            base = BYF().get(target, []) if target else V
            POOLS[nxt] = [w for w in base if fits(w)]
        pool = POOLS[nxt]
        for w in rnd.sample(pool, min(len(pool), 30)):
            nh = half + [w]; n2 = Gen.syl_count(nh)
            if n2 > 16 or (n < 8 < n2): continue
            if not Gen.prefix_ok(list(Gen._flat(Gen.surface(nh)))): continue
            if not ok(nh, off): continue
            r = dfs(nh, halves)
            if r: return r
        return None
    res = dfs([], [])
    if not res: return None
    return [Gen.surface(h) for h in res], [" ".join(h) for h in res]

@functools.lru_cache(None)
def word_nuclei():
    return {w: [nucleus(a) for a in P.aksaras(w)] for w in vocab()}

@functools.lru_cache(None)
def BYF():
    d = collections.defaultdict(list)
    for w in vocab(): d[first_aksara(w)].append(w)
    return dict(d)

def read_interleave(lines, start=2, step=5, n=4):
    A_ = [nucleus(a) for ln in lines for line in G.weights(ln) for a, _ in line]
    return [A_[start + i * step] for i in range(n) if start + i * step < len(A_)]
