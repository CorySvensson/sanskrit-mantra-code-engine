"""Varadā phoneme-semantic algebra (registry key: varada_semantic).

Definition (registry, Varadā-tantra Mantrārthābhidhāna as printed in the Tantrābhidhāna): each
phoneme carries a fixed meaning and a compound bīja is the ordered sum of its phonemes' meanings,
e.g. ha = Śiva, ra = (Brahmā / bhakti), ī = Mahāmāyā, nāda = mother of the universe,
bindu = remover of sorrow, so hrīṃ = their sum.

This is a reading key (a semantic table), not a concealment layout. Its corpus signature is a
phoneme-gloss passage. D2 scanner:
  gloss    a phoneme name (X-kāra, bindu, nāda, ardhacandra) followed within 30 characters by a
           definitional word (ucyate, smṛta, kathita, prokta, īrita, kīrtita, vācaka, bodhaka,
           ākhyāta, artha)
  table    at least 3 different phonemes glossed with gaps of at most 150 characters: a
           mantrārtha (bīja-meaning) table
  null     circular shift of the definitional-word positions against the phoneme names (gloss
           count) and the same shift for the table count
  check    `registry_concordance` counts glosses whose 60-character window carries the
           registry's own example value (hakāra + śiva, īkāra + māyā, bindu + duḥkha).
Limits: the same surface form is used by code-name lexicons (Mātṛkā-nighaṇṭu "hakāraḥ ... smṛtaḥ"),
which give code-names for letters, not meanings; the scanner cannot tell the two genres apart.
Tables are candidates for reading. Character level (unspaced covered).
`decode(bija, table)` splits a bīja into phonemes (consonants as "ha", "ra"; bindu; vowels)
and reads a caller-supplied table keyed the same way as the scanner's phoneme keys.
"""
import re

from ..scanners import sites
from . import _cooc

KEY = "varada_semantic"
NAME = "Varadā Phoneme-Semantic Algebra"
HAS_SCANNER = True
encode = None

_C = r"(?:kṣ|kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|[kgṅcjñṭḍṇtdnpbmyrlvśṣsh])"
PHON_RE = re.compile(r"((" + _C + r"a|ai|au|[aāiīuūṛṝeo])kār|bindu|nād[aoā]|ardhacandr|repha)")
DEF_RE = re.compile(r"(ucyate|ucyete|smṛt|kathit|prokt|īrit|kīrtit|vācak|bodhak|ākhyāt|arthaḥ|arthakaḥ)")
W, GAP, K = 30, 150, 3
VOWELS = {"a", "ā", "i", "ī", "u", "ū", "ṛ", "ṝ", "ḷ", "ḹ", "e", "ai", "o", "au"}
REGISTRY_EXAMPLES = {"ha": re.compile(r"śiv"), "ī": re.compile(r"māy"), "bindu": re.compile(r"duḥkh")}


def _key(m):
    s = m.group(1)
    return s[:-3] if s.endswith("kār") else re.sub(r"[aoā]$", "", s)


def _glosses(f):
    d = [p for p, _ in sites.find(f, DEF_RE, False)]
    out = []
    for p, m in sites.find(f, PHON_RE, False):
        i = sites.near(p + W // 2, d, W // 2)
        if i is not None and d[i] >= p:
            out.append((p, _key(m)))
    return out, d


def decode(bija, table):
    """Split a bīja (e.g. 'hrīṃ') into phonemes and read each from `table` (caller-supplied)."""
    ph, s = [], bija.lower()
    for c in re.findall(r"kṣ|kh|gh|ch|jh|ṭh|ḍh|th|dh|ph|bh|ai|au|[a-zāīūṛṝḷḹṅñṭḍṇśṣ]|ṃ|ḥ", s):
        if c == "ṃ":
            ph.append("bindu")
        elif c == "ḥ":
            ph.append("visarga")
        elif c in VOWELS:
            ph.append(c)
        else:
            ph.append(c + "a")
    return [(p, table.get(p)) for p in ph]


def scan(text):
    f = sites.Flat(text)
    g, _ = _glosses(f)
    out = []
    for c in sites.clusters([(p, k) for p, k in g], GAP, K):
        h = _cooc.site_dict(f, c[0][0], KEY, "gloss_table", phonemes=[k for _, k in c])
        h["line_end"] = f.line(c[-1][0])
        out.append(h)
    return out


def registry_concordance(text):
    f = sites.Flat(text)
    g, _ = _glosses(f)
    return sum(1 for p, k in g if k in REGISTRY_EXAMPLES and REGISTRY_EXAMPLES[k].search(f.s[p:p + 60]))


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    rng = sites.text_rng(seed, name)
    g, d = _glosses(f)
    ph = sites.find(f, PHON_RE, False)
    n = len(f)
    tab_null, gl_null = [], []
    for _ in range(reps):
        off = rng.randrange(n) if n else 0
        ds = sorted((x + off) % n for x in d) if n else []
        gg = []
        for p, m in ph:
            i = sites.near(p + W // 2, ds, W // 2)
            if i is not None and ds[i] >= p:
                gg.append((p, _key(m)))
        gl_null.append(len(gg))
        tab_null.append(len(sites.clusters(gg, GAP, K)))
    return {"glosses": {"real": len(g), "null": gl_null},
            "tables": {"real": len(sites.clusters(g, GAP, K)), "null": tab_null},
            "registry_examples": {"real": registry_concordance(text), "null": None}}
