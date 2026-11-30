"""Engine layer 3: blind decoder for a raw phrase.

Channels:
  bija   - code-word segmentation of every token against the pooled tradition tables
           (+ letter names: X-kāra, repha, bindu, nāda, visarga), then bīja assembly
           (consonants in mention order + one vowel + bindu/visarga) with a prior from the
           mantra inventory (how often the assembled bīja occurs in data/mantra_inventory.csv).
  struct - each structural method's decode tried with its parameter grid (method UNNAMED);
           an output is scored by lexical gain (MW coverage of output minus input) or by
           a numeric match to a known constant.
Every score is compared to the same search on null inputs (bench/evaluate_p3.py: prose units and
shuffled phrases); a reading is reported against that threshold.
Single-method only in v1 (no chains); MDL penalty applies once chains exist.
"""
import collections, functools, math, re
from . import phon as P, keys as K, methods as M
from . import data as _data

ENDS = sorted(["ḥ", "ṃ", "m", "ena", "āt", "asya", "e", "au", "āḥ", "ān", "aiḥ", "ebhyaḥ", "ānām", "eṣu", "ā", "ām", "ayā",
               "āyāḥ", "āyām", "yā", "yām", "yāḥ", "yai", "īm", "ī", "iḥ", "im", "inā", "uḥ", "um", "o", "aḥ", "am", "aṃ",
               "asthitaṃ", "sthitaṃ", "sthaṃ", "stha", "saṃstha", "saṃsthaṃ", "ārūḍhaṃ", "ārūḍha", "ārūḍho", "yuktaṃ", "yuktaḥ", "yukto",
               "samāyuktaṃ", "samāyuktaḥ", "samāyukto", "saṃyutam", "saṃyutaḥ", "yutam", "yuta", "bhūṣitam", "bhūṣitaḥ", "vibhūṣitam",
               "vibhūṣitaḥ", "alaṅkṛtaḥ", "alaṅkṛtam", "āḍhyo", "āḍhyaṃ", "āḍhya", "anvitāḥ", "virājitam", "maṇḍitam", "bhiḥ", "ibhiḥ"], key=len, reverse=True)
OPS = {"yukta", "samāyukta", "saṃyuta", "yuta", "stha", "saṃstha", "sthita", "ārūḍha", "bhūṣita", "vibhūṣita", "alaṅkṛta",
       "āḍhya", "anvita", "virājita", "maṇḍita", "sahita", "bīja", "bījaka", "smṛta", "ucyate", "proktaṃ", "kathita", "mata", "iti"}
OP_SUFFIX = ["sthita", "sthaṃ", "stha", "saṃstha", "ārūḍha", "ārūḍho", "yuktaṃ", "yukta", "yuta", "yuk", "yuṅ", "samāyukta", "saṃyuta",
             "bhūṣita", "vibhūṣita", "alaṅkṛta", "āḍhya", "anvita", "virājita", "maṇḍita", "sahita", "hīna", "rahita", "varjita",
             "bījaka", "bījam", "bījaṃ", "upeta", "āsana", "gata", "okṣita"]
NAMES = False  # seed-name lexicon (data/name_lexicon.csv): '<name>-bīja' -> bīja
NAME_EXCLUDE_FILES = frozenset()   # set per item by the evaluator: a book's own files never support its own items
FORMULA = False  # derivation-formula rows of the inline keys as code-books (keys.formula_codebooks)
INLINE = False  # inline-key code-books in the key store (set by callers / evaluators)
ANTA = False  # "X-ānta" = the letter after X (Padoux 1978: 72 n. 3; Kavaleuskaya 2020: 69, 72); off by default in v0.2-dev
BRIDGE = False  # MW synonym bridge: +0.02 top5 / -0.02 top1 on set A = noise; needs a cleaned gloss dictionary first
STOP = {"idaṃ", "idam", "etat", "etad", "tat", "tad", "tadeva", "eva", "hi", "ca", "tu", "api", "vā", "iti", "ityapi", "atha", "tataḥ",
        "tena", "tasmāt", "tasmāttena", "tenaiva", "yathā", "sarvadā", "devi", "deva", "śive", "pārvati", "maheśvari", "parameśvari",
        "priye", "smṛtam", "smṛtaḥ", "smṛtā", "proktaṃ", "proktam", "proktaḥ", "kathitaṃ", "kathitam", "kathitaḥ", "ucyate", "matam",
        "mataḥ", "matā", "prakīrtitaḥ", "prakīrtitā", "prakīrtitam", "samudīritaḥ", "īritam", "bījaṃ", "bījam", "bījaḥ", "bīja",
        "mantraḥ", "manuḥ", "vidyā", "vakṣyāmi", "śṛṇu", "tava", "snehāt", "uktaḥ", "uktaṃ", "ukto", "uktaste", "syāt", "bhavet", "param",
        "paraṃ", "punaḥ", "evaṃ", "saṃproktaṃ", "nigadyate", "kīrtitaḥ", "vijñeyaḥ", "jñeyaḥ", "dhīmatā", "budhaiḥ", "mahāmanum", "uttamam"}
LETTER_WORDS = {"bindu": "ṃ", "bindumān": "ṃ", "nāda": "ṃ", "ardhacandra": "ṃ", "ardhendu": "ṃ", "candrabindu": "ṃ",
                "visarga": "ḥ", "sarga": "ḥ", "repha": "ra", "vahni": "ra"}

def stem_forms(tok):
    out = {tok}
    for e in ENDS:
        if tok.endswith(e) and len(tok) - len(e) >= 2:
            b = tok[: -len(e)]; out |= {b, b + "a", b + "ā", b + "ī", b + "in"}
    return out

def index(exclude=frozenset()):
    """normalised term -> {letter: weight} pooled over every mantroddhāra / bīja table,
    excluding the given tradition ids. Family keys (keys.FAMILY_KEYS, e.g. the Pāñcarātra list) stay out of the common
    pool; set KEY_FAMILY to decode with one family's tables alone."""
    return _index(exclude, KEY_FAMILY)

KEY_FAMILY = None

@functools.lru_cache(None)
def _index(exclude, family):
    cnt = collections.defaultdict(collections.Counter)
    tables = [(r[0], K.tradition_table(r[0])) for r in K.traditions(family=family) if r[0] not in exclude]
    if INLINE:
        books, _ = K.inline_codebooks()
        tables += [(kid, b) for kid, b in books.items() if kid not in exclude]
    if FORMULA:
        books, _ = K.formula_codebooks()
        tables += [(kid, b) for kid, b in books.items() if kid not in exclude]
    for _, tab in tables:
        for L, terms in tab.items():
            for t in terms:
                for f in {t} | stem_forms(t):
                    if len(f) >= 3: cnt[f][L] += 1
    return {t: {L: n / sum(c.values()) for L, n in c.items()} for t, c in cnt.items()}
index.cache_clear = _index.cache_clear

def letter_name(tok):
    if tok in P.MATRKA51 and tok not in ("a",): return tok
    m = re.match(r"^([a-zāīūṛṝḷḹṅñṭḍṇśṣ]{1,3})(?:śabd|varṇ|akṣar)", tok)
    if m and (m.group(1) in P.MATRKA51 or m.group(1) + "a" in P.MATRKA51):
        x = m.group(1); return x if x in P.MATRKA51 else x + "a"
    m = re.match(r"^([a-zāīūṛṝḷḹṅñṭḍṇśṣ]{1,3})kār", tok)
    if m:
        x = m.group(1); return x if x in P.MATRKA50 else (x + "a" if x + "a" in P.MATRKA50 else None)
    for w, L in LETTER_WORDS.items():
        if tok.startswith(w): return L
    return None

ANTA_RE = re.compile(r"^([a-zāīūṛṝḷḹṅñṭḍṇśṣ]{1,14}?)ānt(?:a|aṃ|am|aḥ|o|ena|asya|e|āt|āḥ|au)?$")
def anta_shift(tok, idx, _inner=False):
    """'X-ānta' (not itself a known code word) -> each letter X can stand for, moved one place on (50-letter order).
    'X-āntānta' moves two places (Bhāskararāya on VM 1.82: śāntānta = sa)."""
    if not _inner and (tok in idx or any(f in idx for f in stem_forms(tok))): return None
    m = ANTA_RE.match(tok)
    if not m: return None
    head = m.group(1)
    d = None
    if ANTA_RE.match(head + "a"):
        d = anta_shift(head + "a", idx, _inner=True)
    if d is None:
        for h in (head + "a", head, head + "ā"):
            ln = letter_name(h) or (h if h in P.MATRKA50 and len(h) > 1 else None)
            if ln: d = {ln: 1.0}; break
            if h in idx: d = idx[h]; break
    if d is None:
        segs = segment(head + "a", idx, mincov=0.7)
        if len(segs) == 1: d = segs[0][1]
    if not d: return None
    order = P.MATRKA50; out = {}
    for L, w in d.items():
        L = "aṃ" if L == "ṃ" else "aḥ" if L == "ḥ" else L
        if L in order and order.index(L) + 1 < len(order):
            nx = order[order.index(L) + 1]; out[nx] = out.get(nx, 0) + w
    return out or None

def segment(tok, idx, maxlen=24, minlen=4, mincov=0.6):
    if tok in STOP: return []
    seq = _segment(tok, idx, maxlen, minlen)
    cov = sum(len(t) for t, _ in seq)
    for op in OP_SUFFIX:
        if tok.endswith(op) or (op + "ṃ") in tok or (op + "ḥ") in tok: cov += len(op) + 1
    seq = [(t, d) for t, d in seq if t not in OP_SUFFIX]
    return seq if cov >= mincov * len(tok) else []

def _segment(tok, idx, maxlen=24, minlen=4):
    """DP split of one token into index terms (with i/u -> y/v sandhi at boundaries); returns
    list of (term, {letter: w}) maximising covered characters."""
    n = len(tok); best = [(0, [])] + [None] * n
    for i in range(n):
        if best[i] is None: continue
        cov, seq = best[i]
        if best[i + 1] is None or best[i + 1][0] < cov: best[i + 1] = (cov, seq)  # skip a char
        for j in range(i + 2, min(n, i + maxlen) + 1):
            if j - i < minlen and not (i == 0 and j == n): continue
            w = tok[i:j]; cands = [w]
            if w[-1] in "yv": cands += [w[:-1] + ("ī" if w[-1] == "y" else "ū"), w[:-1] + ("i" if w[-1] == "y" else "u")]
            if w[-1] == "ā": cands += [w[:-1] + "a"]
            for c in cands:
                d = idx.get(c)
                if d and (best[j] is None or best[j][0] < cov + (j - i)):
                    best[j] = (cov + (j - i), seq + [(c, d)])
    return best[n][1]

PRIOR = "seed_counts"   # "seed_counts": data/seed_counts.csv (seed-word counts over the full mantra inventory of the
                       # source database; strings not shipped). "released_strings": count over data/mantra_inventory.csv.

@functools.lru_cache(None)
def bija_prior():
    """seed word -> number of mantra strings it occurs in; and the total."""
    if PRIOR == "seed_counts":
        c = collections.Counter(dict(_data.seed_counts()))
        return c, sum(c.values())
    c = collections.Counter()
    for m in _data.mantra_strings():
        for w in K.norm(m).replace("ṁ", "ṃ").split():
            w = w.strip("'’\"")
            if 2 <= len(w) <= 8 and (w.endswith("ṃ") or w.endswith("ḥ") or w in ("svāhā", "vaṣaṭ", "vauṣaṭ", "phaṭ", "svadhā")): c[w] += 1
    tot = sum(c.values()); return c, tot

def assemble(letters):
    cons = [l for l in letters if l.endswith("a") and l[:-1] and P.is_cons(l[:-1].replace("kṣ", "k")) or l == "kṣa"]
    vows = [l for l in letters if l in P.VOWELS16 and l not in ("aṃ", "aḥ")]
    end = "ṃ" if ("ṃ" in letters or "aṃ" in letters) else ("ḥ" if ("ḥ" in letters or "aḥ" in letters) else "")
    v = vows[-1] if vows else "a"
    cl = "".join(l[:-1] for l in cons)
    return (cl + v + end) if (cl or vows) else None

def tokens(phrase):
    return [t for t in re.split(r"[\s\-|/.,;:()'’?!]+", K.norm(phrase).replace("ṁ", "ṃ")) if t]

def bija_letters(b):
    """bīja -> set of evidential letters (consonants as 'ka', the vowel unless inherent a, ṃ / ḥ)."""
    out = set()
    for l in P.letters(b):
        if l == "a": continue
        out.add(l)
    return out

@functools.lru_cache(None)
def inventory(min_count=2):
    prior, tot = bija_prior()
    LIMBS = {"namaḥ", "svāhā", "vaṣaṭ", "vauṣaṭ", "phaṭ", "svadhā", "haṃsaḥ", "hsauḥ", "ṭhaṭhaṃ"}
    return {b: c for b, c in prior.items() if (c >= min_count and len(P.aksaras(b)) == 1) or b in LIMBS}

@functools.lru_cache(None)
def name_lexicon():
    """name -> [(bīja, {source_id: count})] from data/name_lexicon.csv (pairs seen in >= 2 books)."""
    lex = {}
    for nm, b, n, nf, src in _data.name_lexicon():
        lex.setdefault(nm, []).append((b, dict(src)))
    return lex
NAME_TOK = re.compile(r"^([a-zāīūṛṝḷḹṅñṭḍṇśṣ]{3,14}?)(?:-)?bīj(?:a|aṃ|am|aḥ|ena|ānām|āni|āya|asya|e|āt)?$")
def name_hits(phrase):
    out = collections.Counter()
    T = tokens(phrase); names = []
    for k, tok in enumerate(T):
        m = NAME_TOK.match(tok)
        if m: names.append(m.group(1).rstrip("-"))
        elif k and tok.startswith("bīj") and T[k - 1] not in STOP and not T[k - 1].endswith(("ṃ", "ḥ", "m", "iti", "asya", "ena", "āni", "āḥ", "aiḥ", "te", "vo", "ro")): names.append(T[k - 1])          # 'lakṣmī-bījaṃ' (tokens() splits the hyphen)
    for nm in names:
        for b, src in name_lexicon().get(nm, []):
            keep = {f: c for f, c in src.items() if f not in NAME_EXCLUDE_FILES}
            if len(keep) >= 2: out[b] += 1.0
    return out

UNIT_W = {}
COMPOSE = False   # build the seed from the code-word units in mention order (consonants, then vowel, then bindu)
def composed(phrase, beam_n=40):
    """candidate seeds assembled from the per-unit letters: each unit contributes one of its top letters or nothing;
    consonants keep mention order, the (last) vowel follows, ṃ / ḥ close. Score = mean chosen weight x share of units used."""
    U = [sorted(u.items(), key=lambda t: -t[1])[:3] for u in UNIT_W.get(phrase, []) if u]
    if not U or len(U) > 9: return {}
    states = [((), (), "", 0.0, 0)]   # consonants, vowels, end, weight sum, units used
    for opts in U:
        nxt = []
        for cons, vows, end, ws, k in states:
            nxt.append((cons, vows, end, ws, k))
            for L, w in opts:
                if L in ("ṃ", "ḥ"): nxt.append((cons, vows, L, ws + w, k + 1))
                elif L in P.VOWELS16: nxt.append((cons, vows + (L,), end, ws + w, k + 1))
                elif L.endswith("a") and len(cons) < 4: nxt.append((cons + (L[:-1],), vows, end, ws + w, k + 1))
        states = sorted(nxt, key=lambda t: -(t[3] / max(t[4], 1)) * (t[4] / len(U)))[:beam_n * 4]
    out = {}; ok_cl = onset_clusters()
    for cons, vows, end, ws, k in states:
        if not cons and not vows: continue
        b = "".join(cons) + (vows[-1] if vows else "a") + end
        if not end or "".join(cons) not in ok_cl: continue     # only consonant clusters attested in known seeds
        sc = (ws / len(U)) ** 0.5 * (ws / max(k, 1)) ** 0.5    # geometric mean of coverage-weighted and mean weight
        out[b] = max(out.get(b, 0), sc)
    return out

@functools.lru_cache(None)
def onset_clusters():
    prior, _ = bija_prior(); out = {""}
    for b in prior:
        if len(P.aksaras(b)) == 1:
            cons, vow, marks = P.aksara_parts(b)
            out.add("".join(cons))
    return frozenset(out)

def evidence(phrase, exclude=frozenset()):
    """per phrase: letter -> max weight over evidence units; direct bīja hits."""
    UNIT_W.pop(phrase, None)
    idx = index(exclude); ev = collections.defaultdict(float); direct = collections.Counter(); units = 0
    unit_sets = []  # per code-word unit: the letters (and bījas) it can stand for
    for tok in tokens(phrase):
        ln = letter_name(tok)
        if ln: ev[ln] = max(ev[ln], 1.0); units += 1; unit_sets.append({ln}); UNIT_W.setdefault(phrase, []).append({ln: 1.0}); continue
        ad = anta_shift(tok, idx) if ANTA else None
        segs = [("anta:" + tok, ad)] if ad else segment(tok, idx)
        if not segs and BRIDGE:
            bd, g = bridged(tok, exclude)
            if bd: segs = [(f"~{g}", bd)]
        for term, d in segs:
            if term in OPS: continue
            UNIT_W.setdefault(phrase, []).append({("ṃ" if L == "aṃ" else "ḥ" if L == "aḥ" else L): w for L, w in d.items() if (L in P.MATRKA51 or L in ("ṃ", "ḥ", "aṃ", "aḥ")) and w >= 0.15})
            units += 1; us = set()
            for L, w in d.items():
                if w >= 0.15: us.add(L); us |= bija_letters(L) if len(L) <= 7 else set()
                if L in inventory() or (len(P.aksaras(L)) <= 3 and (L.endswith("ṃ") or L.endswith("ḥ")) and len(L) > 2):
                    direct[L] += w
                for l in ([L] if L in P.MATRKA51 or L in ("ṃ", "ḥ") else bija_letters(L) if len(L) <= 7 else []):
                    if l == "aṃ": l = "ṃ"
                    if l == "aḥ": l = "ḥ"
                    ev[l] = max(ev[l], w)
            if us: unit_sets.append({("ṃ" if x == "aṃ" else "ḥ" if x == "aḥ" else x) for x in us})
    EVIDENCE_UNITS[phrase] = unit_sets
    return ev, direct, units

EVIDENCE_UNITS = {}
COHERENCE = True

def op_edits(phrase, exclude):
    """'X-hīna' / 'X-rahita' / 'X-varjita' -> remove letter X; returns the set of removed letters."""
    idx = index(exclude); rem = set()
    for tok in tokens(phrase):
        for op in ("hīna", "rahita", "varjita", "vihīna"):
            k = tok.find(op)
            if k > 0:
                left = tok[:k]; ln = letter_name(left)
                cand = [ln] if ln else [max(d, key=d.get) for t, d in segment(left, idx, mincov=0.5)[-1:]]
                rem |= {c for c in cand if c}
    return rem

def edited_variants(b, add, rem):
    """apply removal of letters in rem, and insertion of an added consonant before the vowel."""
    cons, vow, marks = P.aksara_parts(b) if len(P.aksaras(b)) == 1 else (None, None, None)
    if cons is None: return []
    out = []
    cl = [c + "a" for c in cons]
    if rem & set(cl):
        kept = [c for c in cl if c not in rem]
        for a in add:
            if a not in kept and a.endswith("a") and a != "a":
                out.append("".join(x[:-1] for x in kept + [a]) + vow + "".join(marks))
    return out

def decode_bija(phrase, exclude=frozenset(), n=10):
    ev, direct, units = evidence(phrase, exclude)
    if NAMES:
        for b, w in name_hits(phrase).items(): direct[b] += w
    rem = op_edits(phrase, exclude)
    if rem:
        base = [b for b, w in direct.most_common(3)]
        add = [l for l, w in ev.items() if w >= 0.2 and l not in rem]
        for b in base:
            for v in edited_variants(b, add, rem): direct[v] += 1.0
    prior, tot = bija_prior(); inv = inventory()
    strong = {l for l, w in ev.items() if w >= 0.3}
    out = {}
    cand = dict(inv)
    comp = composed(phrase) if COMPOSE else {}
    for b in comp:
        if b not in cand and len(P.aksaras(b)) == 1: cand[b] = 1
    for b in direct:
        if b not in cand and len(P.aksaras(b)) == 1: cand[b] = 1
    for b, c in cand.items():
        need = bija_letters(b)
        if not need: continue
        rec = sum(ev.get(l, 0) for l in need) / len(need)
        prec = len(need & strong) / len(strong) if strong else 0
        f = 2 * rec * prec / (rec + prec) if rec + prec else 0
        sc = f + 0.02 * math.log(c) + 0.5 * min(direct.get(b, 0), 1.0)
        if COHERENCE:  # share of code-word units this bīja explains (a salad of several derivations explains few)
            U = EVIDENCE_UNITS.get(phrase, [])
            if U:
                expl = sum(1 for u in U if b in u or (u & need)) / len(U)
                sc *= 0.4 + 0.6 * expl
        if COMPOSE and b in comp: sc += COMPOSE_W * comp[b]
        out[b] = sc
    return sorted(out.items(), key=lambda t: -t[1])[:n]
COMPOSE_W = 0.5

# ---------------------------------------------------------------- structural channel
@functools.lru_cache(None)
def mw_set(): return frozenset(w for w in K.mw_headwords() if len(w) >= 3)

def lex_cov(s):
    s = re.sub(r"[^a-zāīūṛṝḷḹṃḥṅñṭḍṇśṣ]", "", s); n = len(s)
    if not n: return 0.0
    W = mw_set(); best = [0] * (n + 1)
    for i in range(n):
        best[i + 1] = max(best[i + 1], best[i])
        for j in range(i + 4, min(n, i + 16) + 1):
            if s[i:j] in W: best[j] = max(best[j], best[i] + (j - i))
    return best[n] / n

@functools.lru_cache(None)
def known_constants():
    """the decoder's fixed constant list (data/known_constants.csv). It predates the gold set and is frozen,
    so the engine cannot be tuned to the gold numbers."""
    return dict(_data.known_constants())

def num_score(s):
    s = str(s); best = (0.0, "")
    for k, name in known_constants().items():
        if len(k) >= 4 and s.startswith(k) and len(k) / max(len(s), 1) > best[0] * 0 + 0 and len(k) > len(best[1].split("|")[0]):
            best = (min(1.0, len(k) / 6), f"{k}|{name}")
    return best

def decode_struct(inp):
    out = []
    sy = inp.split() if " " in inp.strip() else P.aksaras(inp)
    flat = "".join(sy)
    base = lex_cov(flat)
    tries = [("vyatyasta_krama", {}), ("viparita", {}), ("vidarbha_interleave", {}), ("grathana_interleave", {}),
             ("circulant_rotation", {})]
    for key, p in tries:
        m = M.REG[key]
        try: res = m.decode(sy if key != "circulant_rotation" else [a for w in sy for a in P.aksaras(w)], **p)
        except Exception: continue
        for cand, w in res[:5]:
            s = "".join(cand)
            gain = lex_cov(s) - base
            if key == "circulant_rotation" and cand: gain = 0.5  # the rotation family itself is the signal
            if key in ("vidarbha_interleave", "grathana_interleave"):
                step = 3 if key == "vidarbha_interleave" else 2
                carriers = [x for i, x in enumerate(sy) if i % step != step - 1] if key == "vidarbha_interleave" else sy[0::2]
                per = len(set(carriers)) <= 2 and len(sy) >= 2 * step
                gain = 0.5 if per else -1
            out.append((key, " ".join(cand) if key in ("vidarbha_interleave", "grathana_interleave", "bhutalipi") else s, gain))
    ls = [x for x in sy]
    if all(x in P.MATRKA51 for x in ls) and len(ls) >= 20:
        for v in ("A", "B"):
            r = M.REG["bhutalipi"].decode(ls, variant=v)[0][0]
            canon = [l for l in M.Bhutalipi.CANON42]
            out.append(("bhutalipi:" + v, " ".join(r), 0.6 if ls == canon else -1))
    aks = P.aksaras(flat); pw = [P.ARYA_VOW.get(P.aksara_parts(a)[1], -1) for a in aks]
    mono = len(aks) >= 2 and all(a <= b for a, b in zip(pw, pw[1:])) and len(set(pw)) >= 2 and base < 0.5
    if mono:
        r = M.REG["aryabhata_alphanumeral"].decode(flat)
        out.append(("aryabhata_alphanumeral:vowel-order", str(r[0][0]), 0.6 + 0.4 * num_score(r[0][0])[0]))
    for key, kw in (("katapayadi", {"order": "ltr"}), ("katapayadi", {"order": "rtl"}), ("aryabhata_alphanumeral", {})):
        try: r = M.REG[key].decode(flat, **kw)
        except Exception: continue
        if r:
            sc, name = num_score(r[0][0]); out.append((f"{key}:{kw.get('order', '')}", str(r[0][0]), sc))
    return sorted(out, key=lambda t: -t[2])

def decode_letter(phrase, exclude=frozenset(), n=5):
    """letter channel: every evidence unit votes its (normalised) letter distribution; one letter out."""
    idx = index(exclude); votes = collections.Counter()
    for tok in tokens(phrase):
        ln = letter_name(tok)
        if ln: votes[ln] += 1; continue
        for term, d in segment(tok, idx):
            if term in OPS: continue
            for L, w in d.items():
                if L in P.MATRKA51: votes[L] += w
    tot = sum(votes.values()) or 1
    return [(L, v / tot) for L, v in votes.most_common(n)]


# ---------------------------------------------------------------- synonym bridge (MW first noun gloss)
GLOSS_RE = re.compile(r"\((?:m|f|n|mf|mn|fn)\.\)\s*(?:a |an |the )?([a-z][a-z\-]{2,20})")
@functools.lru_cache(None)
def _mw_meanings():
    d = collections.defaultdict(list)
    for h, ms in _data.mw_meanings_raw().items():
        d[K.norm(h)].extend(ms)
    return d

@functools.lru_cache(None)
def gloss_head(word):
    """first noun sense's head word ('crow'); None for names ('N. of ...') and adjectives."""
    for m in _mw_meanings().get(word, [])[:6]:
        g = GLOSS_RE.search(m)
        if g and not m.strip().startswith("N.") and "N. of" not in m[:20]:
            w = g.group(1)
            if w not in ("kind", "sort", "species", "particular", "name", "form", "part", "certain"): return w
    return None

@functools.lru_cache(None)
def gloss_index(exclude=frozenset()):
    gi = collections.defaultdict(collections.Counter)
    for t, d in index(exclude).items():
        g = gloss_head(t)
        if g:
            for L, w in d.items(): gi[g][L] += w
    return {g: {L: v / sum(c.values()) for L, v in c.items()} for g, c in gi.items()}

def bridged(tok, exclude=frozenset(), weight=0.4):
    """letter distribution for a token NOT in the tables, via a table term sharing its first noun gloss."""
    for f in sorted(stem_forms(tok), key=len, reverse=True):
        g = gloss_head(f)
        if g:
            d = gloss_index(exclude).get(g)
            if d: return {L: w * weight for L, w in d.items()}, g
    return None, None
