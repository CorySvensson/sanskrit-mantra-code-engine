"""Engine L5 carrier 2: a NUMBER hidden in a śloka by bhūtasaṃkhyā (object-numerals: veda = 4, agni = 3 ...).

Tradition form (colophons, astronomy): the digits are written as one compound of object-words, units digit FIRST
(aṅkānāṃ vāmato gatiḥ, 'numbers run to the left'), followed by mita ('measured') and a cue noun (varṣe 'in the year',
śake 'in the Śaka year'). Example shape: vedāgnimite varṣe = 34.
  compounds(num)            candidate compounds for a number (stems joined with the P4 sandhi engine)
  compose_number(num)       a śloka carrying the number
  keyed_read(lines)         reader who knows the convention: find X-mite, split X into number words, reverse
  scan_numbers(lines)       reader who does NOT know where: every run of >= 2 number words anywhere (for the null)
"""
import itertools
from . import generator as Gen, grammar as G, keys as K, phon as P
from .sandhi import join2

REV = {w: d for d, ws in K.BHUTA_NUM.items() for w in ws}
REV.update({w[:-1]: d for w, d in list(REV.items()) if w.endswith("an") or w.endswith("in")})
CUES = ["varṣe", "śake", "abde"]

def join_compound(stems):
    j = G.slp1(stems[0])
    for s in stems[1:]: j = join2(j, G.slp1(s)).replace(" ", "")
    return G.iast(j)

def compounds(num, limit=400, seed=0):
    import random
    rnd = random.Random(seed); digits = str(num)[::-1]
    pools = [K.BHUTA_NUM[int(d)][:] for d in digits]
    for p in pools: rnd.shuffle(p)
    out = []
    for combo in itertools.islice(itertools.product(*pools), limit):
        stems = [w[:-1] if w.endswith(("an", "in")) else w for w in combo]   # n-stems drop n in compounds (8.2.7): ātman -> ātma-, aśvin -> aśvi-
        out.append(join_compound(stems + ["mite"]))
    return out

def compose_number(num, seed=0, max_nodes=60000):
    cands = [c for c in compounds(num, seed=seed) if 3 <= Gen.nsyl(c) <= 8]
    cue = CUES[seed % len(CUES)]
    return Gen.compose_slots([cands], seed=seed, max_nodes=max_nodes, after={0: cue})

VOCAB = {w: d for w, d in REV.items()}
def split_number(tok):
    """every segmentation of tok into number words (sandhi undone by vidyut's splitter)."""
    vocab = set(VOCAB)
    return list(itertools.islice(Gen.split_known(tok, vocab), 40))

def keyed_read(lines):
    for tok in " ".join(lines).replace("'", "a").split():
        if tok.endswith("mite") and len(tok) > 4:
            for seg in split_number(tok[:-4]):
                return "".join(str(VOCAB[w]) for w in seg)[::-1]
    return None

def scan_numbers(lines, minlen=2):
    """reader without the convention: any token that splits wholly into >= minlen number words."""
    found = []
    for tok in " ".join(lines).replace("'", "a").split():
        t = tok[:-4] if tok.endswith("mite") else tok
        segs = [s for s in split_number(t) if len(s) >= minlen]
        if segs: found.append((tok, "".join(str(VOCAB[w]) for w in segs[0])[::-1]))
    return found
