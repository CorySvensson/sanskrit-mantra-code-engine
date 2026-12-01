"""Engine L5 (P5, v1): compose a cover verse in anuṣṭubh that carries a stated payload.

Method v1 = mantroddhāra cover: each payload letter is written as one of its code-words from a chosen
tradition table (in payload order), with neutral filler particles between them; a depth-first search
fills four 8-syllable pādas so that every half-verse satisfies the śloka rule (grammar.is_sloka_pada_pair).
Sense is not attempted (the engine guarantees form and payload, not poetry).
Check (bench/p5_cover.py): the verse scans as a śloka AND the blind pooled decoder recovers the payload in order.
Needs vidyut (syllable weights).
"""
import functools, random, re
from . import grammar as G, keys as K, phon as P

FILLERS = ["ca", "tu", "hi", "eva", "api", "tathā", "punaḥ", "sadā", "param", "devi", "śive", "atha", "iti", "vai", "sma",
           "sarvadā", "satatam", "nityaśaḥ", "bhaktitaḥ", "kṛpayā", "sureśvari", "parameśvari", "sundari", "mahāprabhe", "śubhānane"]

def nominative(t):
    if t.endswith("a") and len(t) > 2: return t + "ḥ"
    return t

@functools.lru_cache(None)
def nsyl(w): return len(P.aksaras(w))

SANDHI = True
PRUNE = True
def surface(words): return _surface(tuple(words))
@functools.lru_cache(200000)
def _surface(words):
    """the words joined with the P4 sandhi engine (vidyut table), as printed text."""
    if not SANDHI or not words: return " ".join(words)
    from .sandhi import join2
    j = G.slp1(words[0])
    for w in words[1:]: j = join2(j, G.slp1(w))
    return G.iast(j)

def syl_count(words): return len(_flat(surface(words))) if words else 0

def half_ok(words):
    flat = list(_flat(surface(words)))
    return len(flat) == 16 and G.is_sloka_pada_pair(flat[:8], flat[8:]) is not None

ODD_OK = {("L", "G", "G"), ("L", "L", "L"), ("G", "L", "L"), ("G", "G", "G"), ("G", "L", "G")}
def prefix_ok(flat):
    """śloka rule checked on a PARTIAL half-verse. The last syllable is left out (the next word can make it heavy).
    Lets the search drop a dead branch at once instead of after filling all 16 syllables."""
    k = len(flat) - 1
    if k >= 3 and flat[1:3] == ["L", "L"]: return False
    if k >= 7 and tuple(flat[4:7]) not in ODD_OK: return False
    if k >= 11 and flat[9:11] == ["L", "L"]: return False
    for j, want in ((12, "L"), (13, "G"), (14, "L")):
        if k > j and flat[j] != want: return False
    return True

@functools.lru_cache(200000)
def _flat(surf):
    return tuple(w for line in G.weights(surf) for _, w in line)

def candidates(letter, table, unique_terms):
    out = [nominative(t) for t in table.get(letter, {}) if t in unique_terms and 2 <= nsyl(nominative(t)) <= 5 and t.isalpha()]
    return out

def compose(payload, tid=82, seed=0, max_nodes=200000):
    """payload = list of mātṛkā letters (<= 8). Returns (verse_lines, chosen code-words) or None."""
    table = K.tradition_table(tid)
    # use only code-words that are unambiguous in THIS table (one letter), so the reader can decode exactly
    inv = K.invert(table); unique = {t for t, d in inv.items() if len(d) == 1}
    cand = [candidates(l, table, unique) for l in payload]
    # a particle may not double as ANY code-word of the key, even after vowel lengthening in sandhi (sureśvari / sureśvarī)
    lng = lambda x: x.replace("i", "ī").replace("u", "ū")
    keyw = {lng(f) for t in inv for f in (t, nominative(t))}
    fill = [f for f in FILLERS if lng(f) not in keyw]
    # the payload is guaranteed only if the keyed reader gets it back from the PRINTED verse: check, else try other seeds
    for attempt in range(5):
        res = compose_slots(cand, seed=seed + 1000 * attempt, max_nodes=max_nodes, fillers=fill)
        if res and keyed_decode_unsandhi(res[0], tid=tid) == list(payload): return res
    return None

def compose_slots(cand, seed=0, max_nodes=200000, fillers=None, after=None):
    """generic composer: cand[i] = the allowed surface words for payload slot i (in order). after[i] = an optional
    word that must directly follow slot i (a cue word such as varṣe). Fills a śloka with particles around them."""
    payload = cand; after = after or {}

    rnd = random.Random(seed)
    cand = [c[:] for c in cand]
    if any(not c for c in cand): return None
    for c in cand: rnd.shuffle(c)
    fill = (fillers or FILLERS)[:]; nodes = [0]
    def dfs(i, half, halves, used):
        nodes[0] += 1
        if nodes[0] > max_nodes: return None
        n = syl_count(half)
        if n == 16:
            if not half_ok(half): return None
            halves = halves + [half]
            if len(halves) == 2:
                return halves if i == len(payload) else None
            return dfs(i, [], halves, used)
        if n > 16: return None
        if n == 8 and False: pass
        opts = []
        if i < len(payload): opts += [("p", w if (i not in after) else w + " " + after[i]) for w in cand[i][:6]]
        rnd.shuffle(fill); opts += [("f", w) for w in fill[:9]]
        # keep payload pace: need room for the remaining payload words
        for kind, w in opts:
            n2 = syl_count(half + w.split())
            if n2 > 16: continue
            if kind == "f" and (w in half[-2:] or sum(1 for x in half if x in fill) >= 6): continue   # no stacked particles
            if PRUNE and not prefix_ok(list(_flat(surface(half + w.split())))): continue
            core = w.split()[0] if kind == "p" else w
            if n < 8 < syl_count(half + [core]): continue          # a word may not straddle the pāda break (a following cue word may)
            r = dfs(i + (kind == "p"), half + w.split(), halves, used + ([w] if kind == "p" else []))
            if r: return r
        return None
    res = dfs(0, [], [], [])
    if not res: return None
    return [surface(h) for h in res], [" ".join(h) for h in res]

def decode_cover(lines, tid=82):
    """reader with the key (the tradition table): read every unambiguous code-word in order."""
    table = K.tradition_table(tid); inv = K.invert(table)
    out = []
    for w in " ".join(lines).split():
        base = w[:-1] if w.endswith("ḥ") else w
        d = inv.get(base) or inv.get(w)
        if d and len(d) == 1 and w not in FILLERS: out.append(next(iter(d)))
    return out


def keyed_decode_surface(lines, tid=82):
    """reader with the key, reading the PRINTED (sandhi-joined) verse: DP-segment every printed token into
    the key's code-words and the known particles; read the code-words in order."""
    from . import decoder as D
    table = K.tradition_table(tid); idx = {}
    for L, terms in table.items():
        for t in terms:
            for f in {t, nominative(t)} | D.stem_forms(t): idx.setdefault(f, {})[L] = 1.0
    for f in FILLERS: idx[f] = {"·": 1.0}
    out = []
    for tok in " ".join(lines).replace("'", " a").split():
        for term, d in D._segment(tok, idx, minlen=2):
            if "·" in d: continue
            if len(d) == 1: out.append(next(iter(d)))
    return out

def pausa_variants(t):
    """a printed word-end back to its dictionary (pausa) form: o -> aḥ, r/s/ś/ṣ -> ḥ, d -> t, g -> k, ḍ -> ṭ, b -> p (voicing, 8.2.39),
    ṃ -> m, y/v -> i/u."""
    out = [t]
    if t.endswith("o"): out.append(t[:-1] + "aḥ")
    if t[-1:] in ("r", "s", "ś", "ṣ"): out.append(t[:-1] + "ḥ")
    for a, b in (("d", "t"), ("g", "k"), ("ḍ", "ṭ"), ("b", "p"), ("ṃ", "m"), ("m", "ṃ"), ("y", "i"), ("v", "u"), ("y", "ī")):
        if t.endswith(a): out.append(t[:-1] + b)
    if t.endswith("ā"): out += [t[:-1] + "ai", t[:-1] + "āḥ"]   # vai eva -> vā eva (6.1.78 + 8.3.19)
    if t.endswith("a"): out.append(t + "ḥ")            # -aḥ before a vowel other than a drops the visarga (8.3.17-19)
    if t.endswith(("ī", "ū")): out += [t[:-1] + "i", t[:-1] + "u"]   # i/u + i/u fused long (6.1.101): left word keeps its short vowel
    if t.endswith("ī"): out.append(t[:-1] + "iḥ")      # -iḥ before r: visarga dropped, vowel lengthened (8.3.14, 6.3.111)
    if t.endswith("ū"): out.append(t[:-1] + "uḥ")
    if t[-1:] in ("j", "c", "l", "n", "ḍ", "ṭ"): out.append(t[:-1] + "t")   # final t assimilated to the next sound (8.4.40, 8.4.60, 8.4.45, 8.4.41)
    return out

def split_known(tok, vocab, depth=6):
    """all segmentations of a printed token into vocabulary words, undoing sandhi with vidyut's splitter."""
    for v in pausa_variants(tok):
        if v in vocab: yield [v]; break
    if depth == 0: return
    for a, b in G.sandhi_splits(tok, maxn=400):
        for aa in pausa_variants(a):
            if aa in vocab and b:
                for rest in split_known(b, vocab, depth - 1): yield [aa] + rest

def keyed_decode_unsandhi(lines, tid=82):
    table = K.tradition_table(tid); vocab = {}
    for L, terms in table.items():
        for t in terms:
            for f in (t, nominative(t)): vocab.setdefault(f, set()).add(L)
    for f in FILLERS: vocab[f] = {"·"}
    out = []
    import itertools
    for tok in re.sub(r"\s*'", " a", " ".join(lines)).split():
        segs = list(itertools.islice(split_known(tok, vocab), 60))
        if not segs: continue
        # fewest pieces first; then the reading with the most particles (a particle is never a code-word in this key)
        seg = min(segs, key=lambda sg: (len(sg), sum("·" not in vocab[w] for w in sg)))
        for w in seg:
            d = vocab[w]
            if "·" not in d and len(d) == 1: out.append(next(iter(d)))
    return out
