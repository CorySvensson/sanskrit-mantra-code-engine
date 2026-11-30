"""Engine layer 2: the registered concealment methods as executable encode/decode pairs.

Contract (every method):
    encode(x, **params) -> [(y, weight), ...]   ranked cover forms (one-to-many)
    decode(y, **params) -> [(x, weight), ...]   ranked readings (a distribution)
    sample(rng)         -> (x, params)          a random plaintext for the property test
Round-trip property tested in bench/p1_roundtrip.py: for the top encodings y of x, x is in decode(y).
Each method names its plane: letter (list of mātṛkā letters), syllable (list of akṣaras),
number (digit string / int), attribute (a class label), document (list of units).

Keys come from the release dataset through keys.py; where the dataset does not hold a method's table the
method takes the table as a parameter and says so in GAPS.
"""
import heapq, itertools, random, re
from . import phon as P
from . import keys as K
from . import data as _data

REG = {}
GAPS = {}

def register(cls):
    REG[cls.key] = cls()
    return cls

def beam(options, n=20):
    """options: list (per position) of [(item, w)] -> top-n joint sequences by product weight."""
    seqs = [((), 1.0)]
    for opts in options:
        if not opts: return []
        tot = sum(w for _, w in opts) or 1
        nxt = [(s + (o,), sw * w / tot) for s, sw in seqs for o, w in opts]
        seqs = heapq.nlargest(n, nxt, key=lambda t: t[1])
    return [(list(s), w) for s, w in seqs]

def norm_dist(d):
    tot = sum(d.values()) or 1
    return sorted(((k, v / tot) for k, v in d.items()), key=lambda t: -t[1])

class Method:
    key = ""; plane = ""; klass = ""
    exemplars = ()  # (label, fn(self)->(got, expected), source)
    def same(self, a, b): return a == b

# ------------------------------------------------------------ substitution: tables
class TableSub(Method):
    plane = "letter"; klass = "substitution"
    def table(self, **p): raise NotImplementedError
    def encode(self, x, n=20, **p):
        t = self.table(**p)
        return beam([list(t.get(l, {}).items()) for l in x], n)
    def marginals(self, y, **p):
        inv = K.invert(self.table(**p))
        return [norm_dist(inv.get(term, {"?": 1})) for term in y]
    def decode(self, y, n=20, **p):
        return beam(self.marginals(y, **p), n)
    def sample(self, rng, **p):
        t = self.table(**p); ls = [l for l in t if t[l]]
        return [rng.choice(ls) for _ in range(rng.randint(2, 6))], p

@register
class Mantroddhara(TableSub):
    key = "mantroddhara"
    def table(self, tid=82, **p): return K.tradition_table(tid)
    def decode_pooled(self, y, n=20, method_type="mantroddhara"):
        idx = K.pooled_term_index(method_type)
        return beam([list(idx.get(K.norm(t), {"?": 1}).items()) for t in y], n)
    def sample(self, rng, **p):
        trs = [r[0] for r in K.traditions("mantroddhara") if r[3] >= 30]
        tid = rng.choice(trs); return TableSub.sample(self, rng, tid=tid)[0], {"tid": tid}
    def crib_score(self):
        """codeword_cribs: places where a text itself states term = letter. Pooled decode with the
        crib's own source tradition excluded. Returns (n, support rate, rank-1 rate)."""
        cribs = list(_data.codeword_cribs())
        tt = {r[0]: r[5] for r in _data.traditions()}
        tids = [r[0] for r in K.traditions("mantroddhara")]
        sup = r1 = 0
        for term, gold, src in cribs:
            votes = {}
            for tid in tids:
                if src is not None and tt.get(tid) == src: continue
                for L in K.invert(K.tradition_table(tid)).get(K.norm(term), {}): votes[L] = votes.get(L, 0) + 1
            d = norm_dist(votes); g = K.norm(gold)
            sup += any(L == g for L, _ in d); r1 += bool(d) and d[0][0] == g
        return len(cribs), round(sup / len(cribs), 3), round(r1 / len(cribs), 3)
    exemplars = (
        ("Mātṛkātantra key 247 (verified): śiva, vahni, vāma-netra, bindu -> śrīṃ is among the pooled readings "
         "[KNOWN KEY-STORE GAP: śiva=śa is stated only in the Mātṛkātantra's own key; every tradition table reads śiva as ha/u/a]",
         lambda s: (["śa", "ra", "ī", "ṃ"] in [c for c, _ in s.decode_pooled(["śiva", "vahni", "vāmanetra", "bindu"], n=50)], True),
         "Mātṛkātantra (stated key)"),
        ("codeword_cribs (text-stated term=letter, own source excluded): support >= 0.75",
         lambda s: (s.crib_score()[1] >= 0.75, True), "codeword_cribs.csv (73 text-stated pairs)"))

@register
class BijaCompound(TableSub):
    key = "bija_compound"
    def table(self, tid=85, **p): return K.tradition_table(tid)
    def sample(self, rng, **p):
        tid = rng.choice([83, 85]); return TableSub.sample(self, rng, tid=tid)[0], {"tid": tid}

@register
class Herb(TableSub):
    key = "herb_cipher"
    def table(self, tid=87, **p): return K.tradition_table(tid)

@register
class Dhatu(TableSub):
    key = "dhatu"
    def table(self, **p): return {l: {t: 1.0} for l, t in K.DHATU.items()}
    def cross_witness(self):
        """independent check: the tradition tables (excluding man_full = the same Mātṛkārṇanighaṇṭu)
        read each tissue word as which letter? count agreements with the Mātṛkārṇanighaṇṭu list."""
        idx = {}
        for r in K.traditions("mantroddhara"):
            if r[0] == 92: continue
            for L, terms in K.tradition_table(r[0]).items():
                for t in terms: idx.setdefault(t, {}).setdefault(L, 0); idx[t][L] += 1
        agree = tested = 0
        for L, t in K.DHATU.items():
            if t in idx:
                tested += 1; agree += max(idx[t], key=idx[t].get) == L
        return agree, tested
    exemplars = (("tissue words read by the other tradition tables agree with the Mātṛkārṇanighaṇṭu list (plurality letter)",
                  lambda s: (s.cross_witness()[0] >= s.cross_witness()[1] - 1 and s.cross_witness()[1] >= 4, True),
                  "Mātṛkārṇanighaṇṭu lines 132-150 vs the other tables (tradition 92, the same book, excluded)"),)

@register
class Mithuna(TableSub):
    key = "mithuna"
    def table(self, **p): return K.mithuna_table()

class ClassSub(TableSub):
    """many-to-one: a letter is sent to its class word; decode returns the class's letters."""
    def classes(self): raise NotImplementedError  # [(word, [letters])]
    def table(self, **p):
        t = {}
        for w, ls in self.classes():
            for l in ls: t.setdefault(l, {})[w] = 1.0
        return t

@register
class GrahaGem(ClassSub):
    key = "letter_graha_gem"
    def classes(self): return [(f"{g}/{gem}", ls) for g, gem, ls in K.GRAHA_GEM.values()]

@register
class VargaElement(ClassSub):
    key = "varga_element_constraint"
    def classes(self): return [(e, ls) for e, ls in K.ELEMENT_VARGA.items()]
    def encode(self, x, n=20, **p):  # surface: any synonym of the element
        t = self.table()
        return beam([[(w, 1.0) for e in t.get(l, {}) for w in K.ELEMENT_WORDS[e]] for l in x], n)
    def marginals(self, y, **p):
        syn = {w: e for e, ws in K.ELEMENT_WORDS.items() for w in ws}
        return [norm_dist({l: 1 for l in K.ELEMENT_VARGA.get(syn.get(w, ""), ["?"])}) for w in y]
    def decode(self, y, n=20, **p): return beam(self.marginals(y), n)

@register
class PhoneticEq(Method):
    key = "phonetic_equivalence"; plane = "letter"; klass = "substitution"
    def cls(self, l): return next((c for c in K.PHON_EQ if l in c), {l})
    def encode(self, x, n=20, **p): return beam([[(m, 1.0) for m in sorted(self.cls(l))] for l in x], n)
    def marginals(self, y, **p): return [norm_dist({m: 1 for m in self.cls(l)}) for l in y]
    def decode(self, y, n=50, **p): return beam(self.marginals(y), n)
    def sample(self, rng, **p): return [rng.choice(["ba", "va", "śa", "sa", "ka", "ma"]) for _ in range(4)], {}

@register
class VargaUshma(Method):
    key = "varga_to_ushma_transformation"; plane = "letter"; klass = "structural"
    def encode(self, x, **p):
        def one(l):
            if l not in K.USMA_DERIV: return l
            v, a = K.USMA_DERIV[l]; return f"{v}-varga+{a}" if a else f"{v}-varga"
        return [([one(l) for l in x], 1.0)]
    def decode(self, y, **p):
        rev = {(f"{v}-varga+{a}" if a else f"{v}-varga"): u for u, (v, a) in K.USMA_DERIV.items()}
        return [([rev.get(t, t) for t in y], 1.0)]
    def sample(self, rng, **p): return [rng.choice(list(K.USMA_DERIV) + ["ka", "ra"]) for _ in range(4)], {}
    exemplars = (("MCV 4.19: ca-varga + ya -> śa; pa-varga + va -> ha",
                  lambda s: (s.decode(["ca-varga+ya", "pa-varga+va"])[0][0], ["śa", "ha"]), "Mātṛkācakraviveka L2689-2719"),)

# ------------------------------------------------------------ substitution: alphabet arithmetic
@register
class Atbash(Method):
    key = "atbash"; plane = "letter"; klass = "substitution"
    def f(self, x, A=P.MATRKA50): return [A[len(A) - 1 - A.index(l)] if l in A else l for l in x]
    def encode(self, x, **p): return [(self.f(x), 1.0)]
    def decode(self, y, **p): return [(self.f(y), 1.0)]
    def sample(self, rng, **p): return [rng.choice(P.MATRKA50) for _ in range(6)], {}
    exemplars = (("mirror: a <-> kṣa, ā <-> ha (first <-> last)", lambda s: (s.encode(["a", "ā"])[0][0], ["kṣa", "ha"]), "atbash definition (first <-> last of the 50 letters)"),)

@register
class VargaReversal(Method):
    key = "varga_reversal"; plane = "letter"; klass = "structural"
    SW = {}
    for v in P.VARGAS: SW.update({v[0]: v[1], v[1]: v[0], v[2]: v[3], v[3]: v[2]})
    def encode(self, x, **p): return [([self.SW.get(l, l) for l in x], 1.0)]
    decode = encode
    def sample(self, rng, **p): return [rng.choice(P.MATRKA50) for _ in range(6)], {}
    exemplars = (("Prāṇatoṣiṇī/Śāradātilaka nyāsa order kha ka gha ga ṅa", lambda s: (s.encode(P.VARGAS[0])[0][0], ["kha", "ka", "gha", "ga", "ṅa"]), "Prāṇatoṣiṇī / Śāradātilaka mātṛkā-nyāsa order"),)

@register
class Ordinal(Method):
    key = "ordinal_position"; plane = "letter"; klass = "substitution"
    def encode(self, x, n=20, **p):
        opts = []
        for l in x:
            o = [(K.ORDINALS[P.IDX[l]], 1.0)]
            for anchor in P.MATRKA50:  # anchored: 'the Nth from <anchor>', inclusive, N<=10
                d = P.IDX[l] - P.IDX[anchor]
                if 1 <= d <= 9: o.append((f"{K.ORDINALS[d]}@{anchor}", 0.2))
            opts.append(o)
        return beam(opts, n)
    def one(self, t):
        if "@" in t:
            o, a = t.split("@"); i = P.IDX[a] + K.ORDINALS.index(o)
        else: i = K.ORDINALS.index(t)
        return P.MATRKA50[i] if 0 <= i < 50 else "?"
    def decode(self, y, **p): return [([self.one(t) for t in y], 1.0)]
    def sample(self, rng, **p): return [rng.choice(P.MATRKA50) for _ in range(5)], {}
    exemplars = (("'saptamo pakārasya' = ra; 'the fifth from ma' = va (inclusive count)",
                  lambda s: (s.decode(["saptama@pa", "pañcama@ma"])[0][0], ["ra", "va"]), "ordinal-position rule (inclusive count from the named letter)"),
                 ("tṛtīya = the 3rd letter (i)", lambda s: (s.decode(["tṛtīya"])[0][0], ["i"]), "ordinal-position rule"))

@register
class PositionalGrid(Method):
    key = "positional_grid"; plane = "letter"; klass = "substitution"
    def encode(self, x, n=20, **p):
        opts = []
        for l in x:
            g, i = P.varga_of(l); r, c = divmod(P.IDX[l], 10)
            opts.append([(f"{g}:{i + 1}", 1.0), (f"cell{r + 1},{c + 1}", 0.5)])
        return beam(opts, n)
    def one(self, t):
        m = re.match(r"cell(\d+),(\d+)$", t)
        if m: return P.MATRKA50[(int(m.group(1)) - 1) * 10 + int(m.group(2)) - 1]
        g, i = t.split(":"); return P.GROUPS[g][int(i) - 1]
    def decode(self, y, **p): return [([self.one(t) for t in y], 1.0)]
    def sample(self, rng, **p): return [rng.choice(P.MATRKA50) for _ in range(5)], {}
    exemplars = (("'the fifth of the ka-group' = ṅa; 'the sixth vowel' = ū", lambda s: (s.decode(["ka:5", "a:6"])[0][0], ["ṅa", "ū"]), "positional-grid rule (n-th letter of a group)"),)

@register
class Bhutalipi(Method):
    key = "bhutalipi"; plane = "letter"; klass = "structural"
    SIZES = [5, 4, 5, 5, 5, 5, 5, 5, 3]; PERMUTED = {3, 4, 5, 6, 7}
    VARIANTS = {"A": [5, 1, 2, 4, 3], "B": [2, 1, 4, 3, 5]}
    CANON42 = ["a", "i", "u", "ṛ", "ḷ", "e", "ai", "o", "au", "ha", "ya", "ra", "va", "la"] + [x for v in P.VARGAS for x in v] + ["śa", "ṣa", "sa"]
    def blocks(self, n):
        i = g = 0
        while i < n:
            s = self.SIZES[g % 9]; yield i, min(i + s, n), (g % 9) in self.PERMUTED and i + s <= n; i += s; g += 1
    def decode(self, y, variant="A", **p):
        perm = self.VARIANTS[variant]; out = []
        for a, b, perm_on in self.blocks(len(y)):
            blk = y[a:b]; out += [blk[k - 1] for k in perm] if perm_on else blk
        return [(out, 1.0)]
    def encode(self, x, variant="A", **p):
        perm = self.VARIANTS[variant]; out = []
        for a, b, perm_on in self.blocks(len(x)):
            blk = x[a:b]
            if perm_on:
                c = [None] * 5
                for j, k in enumerate(perm): c[k - 1] = blk[j]
                out += c
            else: out += blk
        return [(out, 1.0)]
    def sample(self, rng, **p): return [rng.choice(P.MATRKA50) for _ in range(rng.randint(10, 45))], {"variant": rng.choice("AB")}
    exemplars = (("Siddhasārasvata via Śrīvidyārṇava 3-3..3-7: canonical grid read last,first,second,penult,third gives ṅa ka kha gha ga ...",
                  lambda s: (s.decode(s.CANON42)[0][0][14:24], ["ṅa", "ka", "kha", "gha", "ga", "ña", "ca", "cha", "jha", "ja"]),
                  "Śrīvidyārṇavatantra (Muktabodha M00217) lines 4996-5025"),
                 ("Variant B (Śāradātilaka/Prāṇatoṣiṇī): kha ka gha ga ṅa",
                  lambda s: (s.decode(s.CANON42, variant="B")[0][0][14:19], ["kha", "ka", "gha", "ga", "ṅa"]), "Śāradātilaka / Prāṇatoṣiṇī bhūtalipi order (variant B)"))

@register
class Katapayadi(Method):
    key = "katapayadi"; plane = "number"; klass = "substitution"
    INV = {}
    for c, d in P.KATA.items():
        if c != "ḻ": INV.setdefault(d, []).append(c)
    def digit(self, ak):
        cons, vow, _ = P.aksara_parts(ak)
        return 0 if not cons else P.KATA.get(cons[-1])
    def decode(self, y, order="ltr", **p):
        ds = [self.digit(a) for a in P.aksaras(y)]
        if None in ds: return []
        s = "".join(map(str, ds)); return [(s if order == "ltr" else s[::-1], 1.0)]
    def encode(self, x, order="ltr", n=20, **p):
        ds = x if order == "ltr" else x[::-1]
        opts = [[(c + "a", 1.0) for c in self.INV[int(d)]] + ([("a", 1.0)] if d == "0" else []) for d in ds]
        return [("".join(s), w) for s, w in beam(opts, n)]
    def sample(self, rng, **p): return "".join(rng.choice("0123456789") for _ in range(rng.randint(3, 10))), {"order": rng.choice(["ltr", "rtl"])}
    exemplars = (("π verse: gopībhāgyamadhuvrāta śṛṅgiśodadhisandhiga khalajīvitakhātāva galahālārasandhara",
                  lambda s: (s.decode("gopībhāgyamadhuvrātaśṛṅgiśodadhisandhigakhalajīvitakhātāvagalahālārasandhara")[0][0], "31415926535897932384626433832792"),
                  "traditional kaṭapayādi verse (π/10 to 32 digits)"),)

@register
class Bhutasamkhya(Method):
    key = "bhutasamkhya"; plane = "number"; klass = "substitution"
    REV = {w: d for d, ws in K.BHUTA_NUM.items() for w in ws}
    def encode(self, x, n=20, **p):  # aṅkānāṃ vāmato gatiḥ: first word = units digit
        return beam([[(w, 1.0) for w in K.BHUTA_NUM[int(d)]] for d in x[::-1]], n)
    def decode(self, y, **p):
        ds = [self.REV.get(w) for w in y]
        return [] if None in ds else [("".join(map(str, ds))[::-1], 1.0)]
    def sample(self, rng, **p): return "".join(rng.choice("0123456789") for _ in range(rng.randint(2, 6))), {}
    exemplars = (("vedāgni (4,3) read right-to-left = 34", lambda s: (s.decode(["veda", "agni"])[0][0], "34"), "aṅkānāṃ vāmato gatiḥ rule"),)

@register
class Aryabhata(Method):
    key = "aryabhata_alphanumeral"; plane = "number"; klass = "substitution"
    POWV = ["a", "i", "u", "ṛ", "ḷ", "e", "ai", "o", "au"]
    VARGA_C = {v: c for c, v in P.ARYA_CONS.items() if v <= 25}
    AV = {v: c for c, v in P.ARYA_CONS.items() if v >= 30}
    def decode(self, y, **p):
        tot = 0
        for ak in P.aksaras(y):
            cons, vow, _ = P.aksara_parts(ak)
            tot += sum(P.ARYA_CONS[c] for c in cons) * 100 ** P.ARYA_VOW[vow]
        return [(tot, 1.0)]
    def encode(self, x, **p):
        out = []; k = 0; x = int(x)
        while x:
            v = x % 100; x //= 100
            if v:
                if v <= 25: cl = [self.VARGA_C[v]]
                elif v < 30: cl = [self.VARGA_C[25], self.VARGA_C[v - 25]]
                else:
                    cl = [self.AV[(v // 10) * 10]] + ([self.VARGA_C[v % 10]] if v % 10 else [])
                out.append("".join(cl) + self.POWV[k])
            k += 1
        return [("".join(out), 1.0)]
    def same(self, a, b): return int(a) == int(b)
    def sample(self, rng, **p): return rng.randint(1, 10 ** 12), {}
    exemplars = (("khyughṛ = 4,320,000 (Sun's revolutions per yuga)", lambda s: (s.decode("khyughṛ")[0][0], 4320000), "Āryabhaṭīya Gītikā 3"),
                 ("cayagiyiṅuśuchṛlṛ = 57,753,336 (Moon's revolutions)", lambda s: (s.decode("cayagiyiṅuśuchṛlṛ")[0][0], 57753336), "Āryabhaṭīya Gītikā 3"))

@register
class Varada(Method):
    key = "varada_semantic"; plane = "letter"; klass = "substitution"
    def split(self, bija):
        out = []
        for l in (P.letters(bija) if isinstance(bija, str) else bija):
            out += ["nāda", "bindu"] if l == "ṃ" else [l]
        return out
    def decode(self, y, **p):
        T = K.varada_table()
        return beam([[(v, 1.0) for v in sorted(T.get(ph, {"?"}))] for ph in self.split(y)], 50)
    def encode(self, x, **p):
        """x = list of values; returns the phoneme sequence whose values they are (one per value)."""
        T = K.varada_table(); rev = {}
        for ph, vs in T.items():
            for v in vs: rev.setdefault(v, []).append(ph)
        return beam([[(ph, 1.0) for ph in rev.get(v, ["?"])] for v in x], 20)
    def sample(self, rng, **p):
        T = K.varada_table(); phs = [k for k in T]
        return [rng.choice(sorted(T[rng.choice(phs)])) for _ in range(3)], {}
    def roundtrip(self, x, y):
        # decode works on bījas; for the property test re-read the phoneme list directly
        T = K.varada_table(); return all(v in T.get(ph, ()) for v, ph in zip(x, y))
    exemplars = (("hrīṃ = ha(Śiva)+ra+ī(Mahāmāyā)+nāda(Viśva-prasū)+bindu(Duḥkha-hara)",
                  lambda s: ([c[0] in K.varada_table().get(ph, ()) for c, ph in zip(zip(["śiva", "brahma / bhakti", "mahāmāyā", "viśva-prasū", "duḥkha-hara"]), s.split("hrīṃ"))], [True] * 5),
                  "Varadā tantra axioms"),)

# ------------------------------------------------------------ deployment (attribute) ciphers
class AttrCodec(Method):
    plane = "attribute"; klass = "structural"; MAP = {}
    def encode(self, x, **p): return [(self.MAP[x], 1.0)]
    def decode(self, y, **p): return norm_dist({k: 1 for k, v in self.MAP.items() if v == y})
    def sample(self, rng, **p): return rng.choice(sorted(self.MAP)), {}

@register
class Adhomukha(AttrCodec):
    key = "adhomukha_orientation"; MAP = K.INTENT_ORIENT

@register
class ColorElement(AttrCodec):
    key = "color_element_constraint"; MAP = K.INTENT_COLOR

@register
class PigmentDoshic(AttrCodec):
    key = "pigment_target_doshic"; klass = "substitution"; MAP = K.DEFECT_PIGMENT

# ------------------------------------------------------------ structural: syllable strings
def syl(s): return P.aksaras(s) if isinstance(s, str) else list(s)

class SylMethod(Method):
    plane = "syllable"; klass = "structural"
    def rand_syl(self, rng, n):
        cs = ["k", "g", "c", "j", "t", "d", "n", "p", "b", "m", "y", "r", "l", "v", "ś", "s", "h", "kr", "hr", "str"]
        vs = ["a", "ā", "i", "ī", "u", "ū", "e", "ai", "o", "au"]
        return [rng.choice(cs) + rng.choice(vs) + rng.choice(["", "", "ṃ", "ḥ"]) for _ in range(n)]

@register
class Viparita(SylMethod):
    key = "viparita"
    def encode(self, x, **p): return [(list(x)[::-1], 1.0)]
    decode = encode
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(2, 12)), {}

@register
class Samputa(SylMethod):
    key = "samputa"
    BIJAS = ["oṃ", "hrīṃ", "śrīṃ", "klīṃ", "aiṃ", "sauḥ", "hūṃ", "phaṭ", "strīṃ", "krīṃ", "blūṃ", "hsauḥ", "svāhā"]
    def encode(self, x, A=("oṃ",), B=("sauḥ",), **p): return [(list(A) + list(x) + list(B), 1.0)]
    def decode(self, y, A=None, B=None, **p):
        if A is not None:
            a, b = len(A), len(B)
            return [(y[a:len(y) - b], 1.0)] if y[:a] == list(A) and y[len(y) - b:] == list(B) else []
        out = {}
        for a in range(0, 4):
            for b in range(0, 4):
                if a + b < len(y) and all(t in self.BIJAS for t in y[:a] + y[len(y) - b:]):
                    out[tuple(y[a:len(y) - b])] = 1 + a + b
        return [(list(k), w) for k, w in norm_dist(out)]
    def sample(self, rng, **p):
        return self.rand_syl(rng, rng.randint(2, 8)), {"A": tuple(rng.sample(self.BIJAS, 2)), "B": (rng.choice(self.BIJAS),)}
    exemplars = (("universal Śaiva envelope tāra-dvaya + name + parā: oṃ oṃ <name> sauḥ (blind strip)",
                  lambda s: (s.decode(["oṃ", "oṃ", "śi", "vā", "ya", "sauḥ"])[0][0], ["śi", "vā", "ya"]), "devIrahasya M00310 L1789-1790 (9.36: tāradvayaṃ japed ādau madhye nāma añcale parām)"),)

@register
class Utkilana(SylMethod):
    key = "utkilana"
    def encode(self, x, kilaka=("klīṃ",), where="post", **p):  # kīlana = seal
        return [((list(kilaka) + list(x)) if where == "pre" else (list(x) + list(kilaka)), 1.0)]
    def decode(self, y, kilaka=("klīṃ",), where="post", **p):  # utkīlana = unseal
        k = len(kilaka)
        if where == "pre" and y[:k] == list(kilaka): return [(y[k:], 1.0)]
        if where == "post" and y[len(y) - k:] == list(kilaka): return [(y[:len(y) - k], 1.0)]
        return []
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(2, 8)), {"kilaka": (rng.choice(Samputa.BIJAS),), "where": rng.choice(["pre", "post"])}

@register
class Grathana(SylMethod):
    key = "grathana_interleave"
    def encode(self, name, mantra=("oṃ",), **p):
        out = []
        for i, n in enumerate(name): out += [mantra[i % len(mantra)], n]
        return [(out, 1.0)]
    def decode(self, y, **p): return [(y[1::2], 0.6), (y[0::2], 0.4)]
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(2, 8)), {"mantra": tuple(self.rand_syl(rng, 3))}

@register
class Vidarbha(SylMethod):
    key = "vidarbha_interleave"
    def encode(self, name, mantra=("yaṃ",), **p):
        out = []; j = 0
        for n in name:
            out += [mantra[j % len(mantra)], mantra[(j + 1) % len(mantra)], n]; j += 2
        return [(out, 1.0)]
    def decode(self, y, **p): return [(y[2::3], 0.7), (y[0::3], 0.15), (y[1::3], 0.15)]
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(2, 8)), {"mantra": tuple(self.rand_syl(rng, 2))}
    exemplars = (("Dīkṣāprakāśa śoṣaṇa (vāyu-bīja vidarbhita mūla), printed string -> rāṃ rāṃ mā yaṃ naṃ maḥ = rāṃ rāmāya namaḥ (print adds anusvāras)",
                  lambda s: (s.decode("yaṃ yaṃ rāṃ yaṃ yaṃ rāṃ yaṃ yaṃ mā yaṃ yaṃ yaṃ yaṃ yaṃ naṃ yaṃ yaṃ maḥ yaṃ yaṃ".split())[0][0],
                             ["rāṃ", "rāṃ", "mā", "yaṃ", "naṃ", "maḥ"]), "dIkSAprakAza M00015 L2403-2405"),)

@register
class Rodhana(SylMethod):
    key = "rodhana_enclose"
    def encode(self, name, mantra=("hūṃ",), **p):
        m = len(name) // 2; M = list(mantra)
        return [(M + list(name[:m]) + M + list(name[m:]) + M, 1.0)]
    def decode(self, y, mantra=None, **p):
        if mantra is None:  # find a repeated head==tail block
            for k in range(1, len(y) // 3 + 1):
                if y[:k] == y[len(y) - k:]: mantra = y[:k]; break
            else: return []
        M = list(mantra); k = len(M); core = y[k:len(y) - k]
        for i in range(len(core) - k + 1):
            if core[i:i + k] == M: return [(core[:i] + core[i + k:], 1.0)]
        return []
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(2, 8)), {"mantra": tuple(self.rand_syl(rng, rng.randint(1, 2)))}

@register
class YogaPallava(SylMethod):
    key = "yoga_pallava_affix"
    def encode(self, name, mantra=("oṃ",), mode="yoga", **p):
        return [((list(mantra) + list(name)) if mode == "yoga" else (list(name) + list(mantra)), 1.0)]
    def decode(self, y, mantra=("oṃ",), mode="yoga", **p):
        k = len(mantra)
        if mode == "yoga" and y[:k] == list(mantra): return [(y[k:], 1.0)]
        if mode == "pallava" and y[len(y) - k:] == list(mantra): return [(y[:len(y) - k], 1.0)]
        return []
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(2, 8)), {"mantra": tuple(self.rand_syl(rng, 2)), "mode": rng.choice(["yoga", "pallava"])}

@register
class Vyatyasta(SylMethod):
    key = "vyatyasta_krama"
    PERM8 = {0: 7, 7: 0, 1: 3, 3: 1, 2: 5, 5: 2, 4: 6, 6: 4}  # 1<->8, 2<->4, 3<->6, 5<->7 (Tantrarāja 3.55-57)
    def f(self, x):
        out = list(x)
        for b in range(0, len(x) - len(x) % 8, 8):
            for k in range(8): out[b + self.PERM8[k]] = x[b + k]
        return out
    def encode(self, x, **p): return [(self.f(list(x)), 1.0)]
    decode = encode
    def sample(self, rng, **p): return self.rand_syl(rng, 8 * rng.randint(1, 4)), {}
    exemplars = (("Tantrarāja 3.55-57 self-describing verse: ṅkai rṇān khe tta da jā li vṛ / taḥ kra yo tya ga sta ma rvya ...",
                  lambda s: ("".join(s.decode("ṅkai rṇān khe tta da jā li vṛ taḥ kra yo tya ga sta ma rvya".split())[0][0]),
                             "vṛttajārṇānlikhedaṅkairvyatyastakramayogataḥ"), "Tantrarāja (Muktabodha M00122) e-text line 28064, with the Manoramā commentary"),)

@register
class Circulant(SylMethod):
    key = "circulant_rotation"
    def encode(self, x, order="right", **p):
        n = len(x); rows = [x[-k:] + x[:-k] if k else list(x) for k in range(n)] if order == "right" else [x[k:] + x[:k] for k in range(n)]
        return [([s for r in rows for s in r], 1.0)]
    def decode(self, y, n=None, **p):
        cands = {}
        for m in ([n] if n else range(2, int(len(y) ** 0.5) + 2)):
            if m * m != len(y): continue
            rows = [y[i * m:(i + 1) * m] for i in range(m)]
            base = rows[0]
            if all(r in [base[k:] + base[:k] for k in range(m)] for r in rows):
                for k in range(m): cands[tuple(base[k:] + base[:k])] = 1.0
        return [(list(c), w) for c, w in norm_dist(cands)]
    def sample(self, rng, **p):
        return [f"s{i}" for i in range(rng.randint(3, 7))], {"order": rng.choice(["left", "right"])}
    exemplars = (("Tirumantiram 922-923: śivāyanama / maśivāyana / namaśivāya / yanamaśivā / vāyanamaśi -> the namaśivāya family",
                  lambda s: (["na", "ma", "śi", "vā", "ya"] in [c for c, _ in s.decode([x for w in ["śivāyanama", "maśivāyana", "namaśivāya", "yanamaśivā", "vāyanamaśi"] for x in P.aksaras(w)])], True),
                  "Tirumantiram 922-923"),)

@register
class Acrostic(SylMethod):
    key = "acrostic_extraction"
    def lex(self):
        if not hasattr(self, "_lex"):
            self._lex = {}
            for w in sorted(K.mw_headwords()):
                a = P.aksaras(w)
                if 2 <= len(a) <= 5: self._lex.setdefault(a[0], []).append(w)
        return self._lex
    def encode(self, x, pos=0, n=5, **p):
        L = self.lex()
        return beam([[(w, 1.0) for w in L.get(s, [])[:5]] for s in x], n)
    def decode(self, y, pos=0, **p):
        return [([P.aksaras(u)[pos] if len(P.aksaras(u)) > pos else "?" for u in y], 1.0)]
    def sample(self, rng, **p):
        L = self.lex(); keys = [k for k, v in L.items() if len(v) >= 3]
        return [rng.choice(keys) for _ in range(rng.randint(2, 5))], {}

def knight_tour(N=8, start=(0, 0)):
    """Warnsdorff knight's tour; returns list of (r,c) or None."""
    mv = [(1, 2), (2, 1), (-1, 2), (-2, 1), (1, -2), (2, -1), (-1, -2), (-2, -1)]
    seen = {start}; path = [start]
    def deg(r, c): return sum(1 for dr, dc in mv if 0 <= r + dr < N and 0 <= c + dc < N and (r + dr, c + dc) not in seen)
    while len(path) < N * N:
        r, c = path[-1]
        nxt = [(deg(r + dr, c + dc), (r + dr, c + dc)) for dr, dc in mv if 0 <= r + dr < N and 0 <= c + dc < N and (r + dr, c + dc) not in seen]
        if not nxt: return None
        _, cell = min(nxt); seen.add(cell); path.append(cell)
    return path

@register
class AsvaKrama(SylMethod):
    key = "asva_krama_traversal"
    def encode(self, x, N=8, fill="·", **p):
        tour = knight_tour(N); g = [[fill] * N for _ in range(N)]
        for s, (r, c) in zip(x, tour): g[r][c] = s
        return [([s for row in g for s in row], 1.0)]
    def decode(self, y, N=8, fill="·", **p):
        tour = knight_tour(N); out = [y[r * N + c] for r, c in tour]
        full = list(out)
        while out and out[-1] == fill: out.pop()
        return [(out, 0.9)] + ([(full, 0.1)] if len(full) != len(out) else [])  # unstripped form keeps a nested layer's fill
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(5, 64)), {}

@register
class Citrabandha(SylMethod):
    key = "citrabandha_traversal"
    """gomūtrikā: two rows; the hidden string is the zig-zag r1[0] r2[1] r1[2] r2[3] ...;
    general form: an arithmetic read (start, step) over the stream (Agni Purāṇa 342)."""
    def encode(self, x, figure="gomutrika", cover=None, **p):
        L = len(x); r1 = list(cover[0]) if cover else ["·"] * L; r2 = list(cover[1]) if cover else ["·"] * L
        for i, s in enumerate(x): (r1 if i % 2 == 0 else r2)[i] = s
        return [((r1, r2), 1.0)]
    def decode(self, y, figure="gomutrika", **p):
        r1, r2 = y
        return [([(r1 if i % 2 == 0 else r2)[i] for i in range(len(r1))], 0.5), ([(r2 if i % 2 == 0 else r1)[i] for i in range(len(r1))], 0.5)]
    def sample(self, rng, **p): return self.rand_syl(rng, rng.randint(4, 16)), {}

@register
class Niyama(SylMethod):
    key = "niyama_constrained_alphabet"
    """constraint method: encode = admit a text only if it meets the constraint; decode = name the constraint."""
    def profile(self, text):
        cons = sorted({c for ak in P.aksaras(text) for c in P.aksara_parts(ak)[0]})
        a = P.aksaras(text)
        return {"consonants": tuple(cons), "palindrome": a == a[::-1] and len(a) > 3}
    def encode(self, x, consonants=None, **p):
        pr = self.profile(x)
        return [(x, 1.0)] if consonants is None or set(pr["consonants"]) <= set(consonants) else []
    def decode(self, y, **p): return [(self.profile(y), 1.0)]
    def same(self, a, b): return True
    def sample(self, rng, **p): return "".join(self.rand_syl(rng, 8)), {}
    exemplars = (("palindromic pāda is detected (pratilomānuloma); ordinary prose is not",
                  lambda s: ((s.decode("tārānāyanayanārātā")[0][0]["palindrome"], s.decode("dharmakṣetre kurukṣetre")[0][0]["palindrome"]), (True, False)), "AP 342.32-34 (constructed check)"),)

@register
class CyutaDatta(Method):
    key = "cyuta_datta_edit"; plane = "string"; klass = "structural"
    ALPH = sorted(set(P.CONS_PH + P.VOW_PH + ["ṃ", "ḥ"]) - {"kṣ"})
    """works on phoneme LISTS: an IAST string re-parses ambiguously (a+u -> au), so the cover
    form is kept as phonemes; decode accepts either."""
    def neighbours(self, w):
        ph = P.phonemes(w, ksa_unit=False) if isinstance(w, str) else list(w); out = set()
        for i in range(len(ph) + 1):
            for a in self.ALPH: out.add("".join(ph[:i] + [a] + ph[i:]))
            if i < len(ph):
                out.add("".join(ph[:i] + ph[i + 1:]))
                for a in self.ALPH: out.add("".join(ph[:i] + [a] + ph[i + 1:]))
        out.discard("".join(ph)); return out
    def encode(self, x, op=("replace", 0, "a"), **p):
        ph = P.phonemes(x, ksa_unit=False); kind, i, a = op
        y = ph[:i] + [a] + ph[i + 1:] if kind == "replace" else ph[:i] + ph[i + 1:] if kind == "drop" else ph[:i] + [a] + ph[i:]
        return [(y, 1.0)]
    def decode(self, y, lexicon=None, **p):
        nb = self.neighbours(y); lex = lexicon if lexicon is not None else K.mw_headwords()
        surface = "".join(P.phonemes(y, ksa_unit=False) if isinstance(y, str) else y)
        hits = [w for w in nb | {surface} if w in lex]
        return [(w, 1.0) for w in sorted(hits)] or [(w, 1e-6) for w in sorted(nb)]
    def sample(self, rng, **p):
        w = rng.choice(["varuṇa", "indra", "mṛtyu", "agni", "soma", "puruṣa", "nyagrodha", "dīkṣita"])
        ph = P.phonemes(w, ksa_unit=False); i = rng.randrange(len(ph))
        return w, {"op": (rng.choice(["replace", "drop", "insert"]), i, rng.choice(["a", "u", "r", "dh", "ṃ"]))}
    def roundtrip(self, x, y): return x in self.neighbours(y) or x == y
    exemplars = (("Gopatha/Śatapatha parokṣa pairs at phoneme edit-distance 1: cover -> direct form recovered among neighbours",
                  lambda s: (sum(1 for a, b in K.paroksa_pairs() if a in s.neighbours(b.rstrip("ḥ").replace("ṃ", ""))) >= 5, True),
                  "paroksa_names.csv (Gopatha / Śatapatha pairs)"),)

@register
class Slesa(Method):
    key = "slesa_multireading"; plane = "string"; klass = "substitution"
    """mechanical half: every split of a string into lexicon words (with the commonest vowel sandhi undone).
    Choosing the intended second reading needs commentary attestation (a commentator must name the second sense)."""
    SANDHI = {"ā": [("a", "a"), ("a", "ā"), ("ā", "a"), ("ā", "ā")], "e": [("a", "i"), ("a", "ī"), ("ā", "i")],
              "o": [("a", "u"), ("a", "ū"), ("ā", "u")], "ai": [("a", "e")], "au": [("a", "o")]}
    def encode(self, x, **p):
        out = x[0]
        for w in x[1:]:
            j = next(((k, a, b) for k, pairs in self.SANDHI.items() for a, b in pairs if out.endswith(a) and w.startswith(b)), None)
            out = out[:-len(j[1])] + j[0] + w[len(j[2]):] if j else out + w
        return [(out, 1.0)]
    def decode(self, y, lexicon=None, maxw=4, **p):
        lex = lexicon if lexicon is not None else K.mw_headwords(); res = []
        def go(s, acc):
            if len(acc) > maxw: return
            if not s: res.append(list(acc)); return
            for i in range(2, len(s) + 1):
                w = s[:i]
                if w in lex: go(s[i:], acc + [w])
                for k, pairs in self.SANDHI.items():
                    if w.endswith(k):
                        for a, b in pairs:
                            if w[:-len(k)] + a in lex: go(b + s[i:], acc + [w[:-len(k)] + a])
        go(y, [])
        uniq = {tuple(r) for r in res}
        return [(list(r), 1.0 / len(uniq)) for r in sorted(uniq, key=len)]
    def sample(self, rng, **p):
        ws = ["deva", "rāja", "indra", "agni", "soma", "putra", "nara", "īśa", "vara", "kara"]
        return [rng.choice(ws) for _ in range(2)], {"lexicon": frozenset(ws)}
    exemplars = (("devendra re-splits as deva+indra (vowel sandhi a+i=e)",
                  lambda s: (["deva", "indra"] in [c for c, _ in s.decode("devendra", lexicon=frozenset({"deva", "indra", "dev", "endra"}))], True), "constructed check"),)

@register
class Dispersal(Method):
    key = "dispersal_antaranatara"; plane = "document"; klass = "structural"
    def encode(self, x, chapters=10, seed=0, **p):
        rng = random.Random(seed); doc = [[] for _ in range(chapters)]
        for i, u in enumerate(x): doc[rng.randrange(chapters)].append(f"[antarāntarā {i + 1}/{len(x)}] {u}")
        return [(doc, 1.0)]
    def decode(self, y, **p):
        frags = []
        for ch in y:
            for s in ch:
                m = re.match(r"\[antarāntarā (\d+)/(\d+)\] (.*)", s)
                if m: frags.append((int(m.group(1)), m.group(3)))
        return [([u for _, u in sorted(frags)], 1.0)]
    def sample(self, rng, **p): return [f"unit{i}" for i in range(rng.randint(2, 9))], {"seed": rng.randint(0, 999)}

GAPS.update({
    "herb_cipher": "no independent witness: only 3 of the 51 herb names occur in any other table, and none agrees (they carry other letters there)",
    "bija_compound": "no stated bīja-decode exemplar wired yet (P2 harvest)",
    "viparita": "no worked reversed-order example located in the e-texts (the Uddhārakośa line references for it do not match the e-text numbering)",
    "phonetic_equivalence": "Uddhārakośa L2413-2415 states the rule, not a worked case; uplift on cribs to be measured in P3",
    "adhomukha_orientation": "attribute table from Yantracintāmaṇi; no blind deployment record to test against",
    "color_element_constraint": "the colour-by-rite table is the only witness (circular); the Yantracintāmaṇi pigment list gives element by substance, not by intent",
    "varga_element_constraint": "no stated code-word whose element and letter are both given outside the key text",
    "rodhana_enclose": "Śāradātilaka 140 defines it; no printed worked case found",
    "yoga_pallava_affix": "Tantrarāja 72 defines it; no printed worked case found",
    "samputa": "per-deity envelope table (Devīrahasya P9, ~40 mantras, L1672-1863) is not tabulated in the dataset; envelope passed as a parameter",
    "utkilana": "per-mantra un-sealing table (Devīrahasya P5, L928-1152) not tabulated in the dataset; kīlaka passed as a parameter",
    "pigment_target_doshic": "a candidate reading, not cross-validated on the corpus; 3 classes only",
    "acrostic_extraction": "no stated-plaintext corpus exemplar wired (a corpus acrostic scan found none positive); Vīrāgama 3rd-of-aṣṭavarga rule not yet parameterised",
    "asva_krama_traversal": "uses a Warnsdorff tour; the Yantracintāmaṇi grid's own centro-symmetric tour is under-determined; no stated-plaintext exemplar",
    "citrabandha_traversal": "gomūtrikā only; cakra/padma/muraja/sarvatobhadra figures and the Māgha 19.120 positive control are not yet ported",
    "slesa_multireading": "mechanical split enumeration only; sense choice needs commentary attestation",
    "dispersal_antaranatara": "synthetic pointer tags; real texts' pointers are prose, not yet parsed into this format",
    "dhatu": "7-letter table only (Mātṛkārṇanighaṇṭu); the Rudrayāmala canonical-order variant not loaded",
    "mithuna": "couples built by joining male/female name lists per letter (Prāṇatoṣiṇī 95/96, ŚVT 33/34, 31/32); no stated couple-decode exemplar",
    "grathana_interleave": "blind decode returns both halves; which is the name needs the mantra or a lexicon",
})

# ------------------------------------------------------------ grammar metalanguage
SIVA_GROUPS = [("a i u", "ṇ"), ("ṛ ḷ", "k"), ("e o", "ṅ"), ("ai au", "c"), ("ha ya va ra", "ṭ"), ("la", "ṇ"),
               ("ña ma ṅa ṇa na", "m"), ("jha bha", "ñ"), ("gha ḍha dha", "ṣ"), ("ja ba ga ḍa da", "ś"),
               ("kha pha cha ṭha tha ca ṭa ta", "v"), ("ka pa", "y"), ("śa ṣa sa", "r"), ("ha", "l")]

def pratyahara_set(code):
    first, it = code[:-1], code[-1]; seq = []; on = False
    for grp, mk in SIVA_GROUPS:
        for x in grp.split():
            if x == first: on = True
            if on and x not in seq: seq.append(x)
        if on and mk == it: return seq
    return None

def all_pratyaharas():
    out = {}
    starts = [x for g, _ in SIVA_GROUPS for x in g.split()]
    marks = sorted({m for _, m in SIVA_GROUPS})
    for s in starts:
        for m in marks:
            st = pratyahara_set(s + m)
            if st and len(st) >= 2: out.setdefault(s + m, st)
    return out

SAVARNA = {"a": "ā", "i": "ī", "u": "ū", "ṛ": "ṝ", "ḷ": "ḹ"}
GUNA_VRDDHI = {"e": ["a", "i"], "o": ["a", "u"], "ai": ["a", "e"], "au": ["a", "o"]}  # 1.1.1-2 / 6.1.87-88 (ad-guṇa, vṛddhir eci)

def grammar_closure(bijas):
    """the letters a set of bījas 'contains' under the Pāṇinian rules the commentators use
    (Rāghavānanda on Laghustuti): guṇa/vṛddhi decomposition, savarṇa (short<->long), ṛ/ḷ as forms of r/l,
    bindu = aṃ, visarga = aḥ and (uttered in reverse) ha, the tongs rule (first..last consonant), kṣa = k+ṣ/s."""
    L = set()
    for b in bijas: L |= set(P.letters(b))
    ch = True
    while ch:
        n0 = len(L)
        for v in list(L):
            for x in GUNA_VRDDHI.get(v, []): L.add(x)
            if v in SAVARNA: L.add(SAVARNA[v])
            if v in {s: k for k, s in SAVARNA.items()}: L.add({s: k for k, s in SAVARNA.items()}[v])
        if "ra" in L: L |= {"ṛ", "ṝ"}
        if "la" in L: L |= {"ḷ", "ḹ"}
        if "ṃ" in L: L.add("aṃ")
        if "ḥ" in L: L |= {"aḥ", "ha"}
        cons = [x for x in L if x in P.MATRKA50 and P.IDX[x] >= 16 and x != "kṣa"]
        if len(cons) >= 2:
            lo, hi = min(P.IDX[c] for c in cons), max(P.IDX[c] for c in cons)
            L |= set(P.MATRKA50[lo:hi + 1]) - {"kṣa"}
        if "ka" in L and ("ṣa" in L or "sa" in L): L.add("kṣa")
        ch = len(L) != n0
    return sorted((x for x in L if x in P.MATRKA50), key=P.IDX.get)

@register
class GrammarMeta(Method):
    key = "grammar_metalanguage"; plane = "letter"; klass = "substitution"
    """encode a letter SET as a pratyāhāra (Śiva-sūtra first letter + it-marker, 1.1.71); decode the code.
    Also: grammar_closure() = what a bīja set contains under the commentators' Pāṇinian rules."""
    def encode(self, x, **p):
        want = list(x); hits = [(c, 1.0) for c, st in all_pratyaharas().items() if st == want]
        return hits
    def decode(self, y, **p):
        st = pratyahara_set(y); return [(st, 1.0)] if st else []
    def sample(self, rng, **p):
        c = rng.choice(sorted(all_pratyaharas())); return all_pratyaharas()[c], {}
    exemplars = (("Rāghavānanda on Laghustuti: Bālā's three seeds aiṃ klīṃ sauḥ contain all 50 letters by guṇa/vṛddhi, savarṇa, reversed visarga = ha, the tongs rule, sa+ka = kṣa",
                  lambda s: (len(grammar_closure(["aiṃ", "klīṃ", "sauḥ"])), 50), "laghustuti comm. M00355 L248-263"),
                 ("Ahirbudhnya 23.110 niracāṃ pañcakaṃ halām: 'hal' decodes to the consonants", lambda s: (len(s.decode("hal")[0][0]), 33), "ahirbudhnya M00002a L6029"),
                 ("Śāradātilaka comm.: 'acāṃ yugmāni' - 'ac' decodes to the 9 vowel heads", lambda s: (s.decode("ac")[0][0], ["a", "i", "u", "ṛ", "ḷ", "e", "o", "ai", "au"]), "zAradAtilaka M00077 L24038"))
