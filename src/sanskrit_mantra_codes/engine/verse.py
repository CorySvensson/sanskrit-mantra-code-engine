"""Engine L5: MEANINGFUL verses (composer in the loop), checked and searched by the engine.

The author writes each pāda as a PADAPĀṬHA (the analysed text: words in pausa form, compound members joined by '-').
Alternatives are written as  [a|b|c]  (one word or member each) and bhūtasaṃkhyā numbers as  {253:aiḥ}  (a compound
of object-numerals for 253, units digit first, the last member an a-stem carrying the ending aiḥ).
The engine:
  expand(pada)              every reading of a templated pāda (cartesian product)
  samhita(words)            the printed text: compound members and words joined by the P4 sandhi engine
  check(verse_pp)           meter (śloka rule), every member looked up in the vidyut kosha (unknown members listed),
                            the printed text, and every carrier read back FROM THE PRINTED TEXT
  search(verse_tpl, want)   all readings of a templated verse that scan; optional hidden-layer target
Readers (they see only the printed verse):
  read_bhuta(text)          every token that splits wholly into >= 2 number words (+ case ending): its number
  read_kata_openings(pādas) kaṭapayādi digits of the first akṣara of each pāda, read right to left (classical)
"""
import functools, itertools, os, re
from . import grammar as G, keys as K, phon as P
from .sandhi import join2
from . import generator as Gen

# ---------------- templates
NUMW = {d: [w for w in ws] for d, ws in K.BHUTA_NUM.items()}
NUMW[1] = NUMW[1] + ["eka"]                       # the plain numeral one (khakhakhaika = 1000)
A_STEMS = {d: [w for w in ws if w.endswith("a")] for d, ws in NUMW.items()}

def stem(w): return w[:-1] if w.endswith(("an", "in")) else w   # n-stems drop n in compounds (8.2.7)

def num_compounds(num, ending, limit=4000):
    digits = str(num)[::-1]
    pools = [NUMW[int(d)] for d in digits[:-1]] + [A_STEMS[int(digits[-1])]]
    out = []
    for combo in itertools.islice(itertools.product(*pools), limit):
        ms = [stem(w) for w in combo]
        ms[-1] = ms[-1][:-1] + ending if ending else ms[-1]
        out.append("-".join(ms))
    return out

TOK = re.compile(r"\[[^\]]+\]|\{[^}]+\}|[^\s\[\]{}]+")
TOP = re.compile(r"\[[^\]]*\][^\s\[]*|[^\s\[]+(?:\[[^\]]*\][^\s\[]*)*")
def _expand_word(word):
    opts = []
    for s in TOK.findall(word):
        if s.startswith("["): opts.append(s[1:-1].split("|"))
        elif s.startswith("{"):
            n, e = s[1:-1].split(":"); opts.append(num_compounds(int(n), e))
        else: opts.append([s])
    return [["".join(x)] for x in itertools.product(*opts)]

def expand(pada):
    """'pūrṇa-bhāre [atha|tu] riktena' -> list of word lists. A bracket whose options contain spaces is a PHRASE
    alternative ('[riktam dagdhe|nirdagdhe riktam]'); options may themselves contain {num:ending}."""
    parts = []
    for item in TOP.findall(pada):
        if item.startswith("[") and " " in item[1:item.index("]")]:
            alts = item[1:item.index("]")].split("|"); sub = []
            for a in alts: sub += expand(a)
            parts.append(sub)
        else: parts.append(_expand_word(item))
    return [sum(x, []) for x in itertools.product(*parts)]

# ---------------- sandhi + meter
@functools.lru_cache(None)
def join_word(w):
    ms = w.split("-"); j = G.slp1(ms[0])
    for m in ms[1:]: j = join2(j, G.slp1(m)).replace(" ", "")
    return j

@functools.lru_cache(200000)
def _samhita(words):
    j = join_word(words[0])
    for w in words[1:]: j = join2(j, join_word(w))
    return G.iast(j)
def samhita(words): return _samhita(tuple(words))

def weights_of(text): return [w for line in G.weights(text) for _, w in line]
def aksaras_of(text): return [a for line in G.weights(text) for a, _ in line]

def half_scan(a_words, b_words):
    """printed half-verse + its śloka kind (or None). Sandhi runs across the pāda break, as printed."""
    txt = samhita(a_words + b_words); W = weights_of(txt)
    if len(W) != 16: return txt, None
    # the break must fall between words: the a-pāda alone must be 8 akṣaras when printed
    if len(weights_of(samhita(a_words))) != 8: return txt, None
    return txt, G.is_sloka_pada_pair(W[:8], W[8:])

def padas_of(half_text):
    """split a printed half-verse into its two pādas at a word boundary (the first word whose akṣaras pass 8)."""
    toks = half_text.split(); n = 0
    for i in range(len(toks)):
        n = len(aksaras_of(" ".join(toks[:i + 1])))
        if n >= 8: return " ".join(toks[:i + 1]), " ".join(toks[i + 1:])
    return half_text, ""

# ---------------- lexicon check (vidyut kosha)
@functools.lru_cache(None)
def _kosha():
    import vidyut.kosha as k
    return k.Kosha(os.path.join(G.data_dir(), "kosha"))

AVYAYA = {"ca", "tu", "hi", "eva", "api", "atha", "iti", "vai", "tathā", "punaḥ", "sadā", "yadi", "nanu", "khalu", "atra", "tatra", "yathā", "ataḥ", "na", "ha", "iva", "sma", "kila"}
UPASARGA = {"niḥ", "nis", "nir", "vi", "pra", "sam", "saṃ", "ā", "upa", "anu", "abhi", "adhi", "pari", "ava", "ud", "ut", "sa"}
COINAGES = {}   # member -> gloss, filled by the caller for modern technical coinages (stated, never hidden)

def _forms(slp):
    out = [slp]
    if slp.endswith("H"): out += [slp[:-1] + "s", slp[:-1] + "r"]
    if slp.endswith("M"): out.append(slp[:-1] + "m")
    return out

ATTESTATION = None   # optional hook: callable(form) -> number of corpus files where the exact form occurs
def attested(form):
    """fallback for member_ok: corpus attestation of a final member the kosha does not know.
    The release ships no corpus index, so by default this is NOT CHECKED and returns 0 (the member is reported as
    unknown). Set verse.ATTESTATION to a callable(form) -> count (for example a full-text index of your own corpus)
    to enable it."""
    if ATTESTATION is None: return 0
    return _attested(ATTESTATION, form)

@functools.lru_cache(None)
def _attested(hook, form):
    try: return int(hook(form) or 0)
    except Exception: return 0

def _coinage(m):
    """a coinage stem with a case ending (amlajana -> amlajanena: the stem vowel is replaced by the ending)."""
    return any(m == c or (m.startswith(c[:-1]) and len(m) - len(c) <= 4) for c in COINAGES)

@functools.lru_cache(None)
def member_ok(m, final):
    if m in AVYAYA or _coinage(m): return True
    if not final and m in UPASARGA: return True
    K_ = _kosha(); s = G.slp1(m)
    tries = _forms(s) if final else [s, s + "s", s + "m", s + "H", s[:-1] + "e" if s.endswith("i") else s, s + "n"]
    if any(K_.get(t) for t in tries): return True
    return final and attested(m) > 0

def lexicon_check(words):
    bad = []
    for w in words:
        ms = w.split("-")
        for i, m in enumerate(ms):
            if not member_ok(m, i == len(ms) - 1): bad.append(m)
    return bad

# ---------------- readers (printed text only)
NUMVOCAB = {}
for d, ws in NUMW.items():
    for w in ws: NUMVOCAB[stem(w)] = d; NUMVOCAB[w] = d
ENDINGS = ["ābhiḥ", "aiḥ", "āḥ", "ā", "eṣu", "ena", "ebhyaḥ", "e", "am", "aṃ", "aḥ", "o", "air", "ais", "aiś", "āṃś", "ān", "mite", "mitāḥ", "mitaiḥ", "mitam", "mitaṃ", "mitā"]

def _split_num(t, depth=8):
    """all segmentations of t into number words (internal sandhi undone with vidyut's splitter)."""
    if t in NUMVOCAB: yield [t]
    if depth == 0: return
    for a, b in G.sandhi_splits(t, maxn=200):
        for aa in Gen.pausa_variants(a):
            if aa in NUMVOCAB and b:
                for rest in _split_num(b, depth - 1): yield [aa] + rest

def read_bhuta(text, minlen=2):
    found = []
    for tok in text.replace("'", "a").replace("|", " ").replace("/", " ").split():
        best = None
        for e in [""] + ENDINGS:
            if e and not tok.endswith(e): continue
            core = tok[:-len(e)] if e else tok
            for base in {core, core + "a"}:
                for seg in itertools.islice(_split_num(base), 20):
                    if len(seg) >= minlen and (best is None or len(seg) > len(best)): best = seg
            if best: break
        if best: found.append((tok, "".join(str(NUMVOCAB[w]) for w in best)[::-1]))
    return found

def kata_digit(ak):
    """kaṭapayādi value of an akṣara by its ONSET (the consonants before the vowel; in a cluster the last counts).
    A word-final consonant (tad) is the coda of the akṣara and does not count."""
    ph = P.phonemes(ak, ksa_unit=False); onset = []
    for p in ph:
        if P.is_vowel(p): break
        if P.is_cons(p): onset.append(p)
    return 0 if not onset else P.KATA.get(onset[-1])

def read_kata_openings(padas):
    """first akṣara of each pāda -> digit; classical order (aṅkānāṃ vāmato gatiḥ): the first pāda is the units digit."""
    ds = [kata_digit(aksaras_of(p.split()[0])[0]) for p in padas]
    return "".join(map(str, ds))[::-1]

# ---------------- search
def verse_readings(tpl):
    """tpl = (a, b, c, d) templated pādas. Yields (printed_halves, kinds, words) for every scanning reading."""
    halves = []
    for a_t, b_t in ((tpl[0], tpl[1]), (tpl[2], tpl[3])):
        ok = []
        for a in expand(a_t):
            for b in expand(b_t):
                txt, kind = half_scan(a, b)
                if kind: ok.append((txt, kind, a + ["/"] + b))
        halves.append(ok)
    for h1, h2 in itertools.product(*halves):
        yield (h1[0], h2[0]), (h1[1], h2[1]), (h1[2], h2[2])

def check(halves_txt, words):
    padas = [*padas_of(halves_txt[0]), *padas_of(halves_txt[1])]
    flatw = [w for h in words for w in h if w != "/"]
    return {"printed": halves_txt, "padas": padas, "meter": G.meter("\n".join(halves_txt)),
            "unknown_members": lexicon_check(flatw), "bhutasamkhya": read_bhuta(" ".join(halves_txt)),
            "kata_openings": read_kata_openings(padas)}

# ---------------- herb cipher reader (varṇauṣadhi, tradition table 87): plant names in order -> letters
def _herb_vocab():
    t = K.tradition_table(87); inv = K.invert(t); voc = {}
    for h, d in inv.items():
        if len(d) != 1: continue
        L = next(iter(d)); st = h
        forms = {st, st + "m", st + "ḥ"} | ({st[:-1] + "īm", st[:-1] + "yau", st[:-1] + "yā"} if st.endswith("ī") else {st[:-1] + "au", st[:-1] + "ān", st[:-1] + "āḥ", st[:-1] + "am"})
        for f in forms: voc[f] = L
    return voc

def read_herb(text):
    voc = _herb_vocab(); out = []
    for tok in text.replace("'", "a").split():
        segs = list(itertools.islice(Gen.split_known(tok, set(voc)), 30))
        if segs:
            seg = min(segs, key=len); out += [voc[w] for w in seg]
    return out
