"""Color-class element constraint (registry key: color_element_constraint).

Definition (Yantracintāmaṇi A1-A7 pigment lists): the pigment or
substrate colour carries the act class independent of the letters. Registry mapping:
yellow -> stambhana (pṛthvī), white -> śānti (cooling), red -> vaśya / ākarṣaṇa and also
māraṇa, black -> māraṇa / abhicāra. A five-pigment compound = the five elements.

The colour is a physical property of the ink, so there is no covert signature in a text. The
scanner tests the stated correspondence where texts describe it:
  site     a colour word within 60 characters of a pigment / writing / substrate word
           (likh, lekh, maṣī, dravya, vastra, puṣpa, candana, lepa, yantra, bhūrja, patra)
  act      the nearest act word within 250 characters (stambhana, śānti, vaśya group,
           māraṇa group)
  test     concordance: how many (colour, act) site pairs follow the registry mapping, against a
           label null (act labels permuted among the same sites). Also a co-occurrence count
           (colour sites near any act word) against a circular-shift null.
Limits: kṛṣṇa is also the god's name and rakta also means "attached"; the null absorbs base
rates. The mapping tested is the registry's; other ṣaṭkarma colour schemes exist in the
tradition and will show as non-concordant. Character level (unspaced covered).
"""
import re

from ..scanners import sites
from . import _cooc

KEY = "color_element_constraint"
NAME = "Color-class element constraint (pigment/substrate → element-class)"
HAS_SCANNER = True
encode = None
decode = None

COLOR = {"yellow": re.compile(r"(pīt|haridr|haritāl)"),
         "white": re.compile(r"(śvet|śukl|dhaval)"),
         "red": re.compile(r"(rakt|lohit|aruṇ|kuṅkum|kuṃkum|sindūr)"),
         "black": re.compile(r"(kṛṣṇ|kajjal|nīl[aā]|asit)")}
COLOR_RE = re.compile("|".join(r.pattern for r in COLOR.values()))
ACT = {"stambhana": re.compile(r"(stambh|staṃbh)"),
       "santi": re.compile(r"(śānt(?:[iīy]|aye)|śāṃt(?:[iīy]|aye))"),
       "vasya": re.compile(r"(vaśy|vaśīk|ākarṣ|mohan)"),
       "marana": re.compile(r"(māraṇ|uccāṭ|vidveṣ|abhicār)")}
ACT_RE = re.compile("|".join(r.pattern for r in ACT.values()))
PIGMENT = re.compile(r"(likh|lekh|maṣ[iī]|dravy|vastr|puṣp|candan|caṃdan|lep|yantr|yaṃtr|bhūrj|patr|varṇak)")
RULE = {("yellow", "stambhana"), ("white", "santi"), ("red", "vasya"), ("red", "marana"),
        ("black", "marana")}
W_PIG, W_ACT = 60, 250


def _pairs(f):
    sites_, _, _ = _cooc.pair_sites(f, COLOR_RE, PIGMENT, W_PIG)
    acts = sites.find(f, ACT_RE, False)
    apos = [p for p, _ in acts]
    out = []
    for p, m, _ in sites_:
        j = sites.near(p, apos, W_ACT)
        out.append((p, _cooc.label_of(m.group(0), COLOR),
                    _cooc.label_of(acts[j][1].group(0), ACT) if j is not None else None))
    return out, apos


def scan(text):
    f = sites.Flat(text)
    pairs, _ = _pairs(f)
    return [_cooc.site_dict(f, p, KEY, "pigment_color", color=c, act=a,
                            concordant=(c, a) in RULE) for p, c, a in pairs]


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    rng = sites.text_rng(seed, name)
    pairs, apos = _pairs(f)
    cpos = [p for p, _, _ in pairs]
    with_act = [(c, a) for _, c, a in pairs if a]
    conc, conc_null = _cooc.concordance_test(with_act, RULE, reps, rng)
    return {"sites_near_act": {"real": sites.cooc_count(cpos, apos, W_ACT),
                               "null": sites.shift_null(cpos, apos, W_ACT, len(f), reps, rng)},
            "concordant": {"real": conc, "null": conc_null}}
