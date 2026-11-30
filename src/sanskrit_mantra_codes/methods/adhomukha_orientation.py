"""Adhomukha orientation (registry key: adhomukha_orientation).

Definition (registry, Yantracintāmaṇi māraṇa and uccāṭana sections): the yantra is written in
its normal form and then placed face down (adhomukha): buried, hung upside down, pressed to the
ground. The registry reads the orientation as the act-class signal: face down = uccāṭana /
māraṇa (hostile acts); face up = vaśya / śānti.

The method lives in the physical placement, so it leaves no covert signature in a text. The
D2 scanner therefore does two honest things:
  1. Attestation: an orientation word (adhomukha, avāṅmukha, nyagmukha, adhovaktra, adhaḥśiras)
     within 80 characters of a yantra / writing / burial word. Null: circular shift of the
     context positions (does the orientation word sit next to yantra words more than chance?).
  2. The registry's decode rule as a test: among attestation sites, is a hostile-act word
     (uccāṭana, māraṇa, vidveṣa, stambhana, abhicāra) nearer (within 250 characters) than
     chance? Null: circular shift of the act positions. The face-up word ūrdhvamukha is counted
     the same way as a contrast.
Limits: adhomukha is also a hand or body posture and a lotus or vessel position; the null
absorbs the base rate but single sites may be non-yantra. Character level (unspaced covered).
"""
import re

from ..scanners import sites
from . import _cooc

KEY = "adhomukha_orientation"
NAME = "Adhomukha-orientation (face-down placement) sub-method"
HAS_SCANNER = True
encode = None
decode = None

ORIENT = re.compile(r"(adhomukh|avāṅmukh|avāṅ mukh|nyagmukh|adhovaktr|adhaḥśir|adhaśśir|avākśir)")
UP = re.compile(r"(ūrdhvamukh|ūrdhvavaktr|uttānamukh)")
YCTX = re.compile(r"(yantr|yaṃtr|cakr|likh|lekh|bhūrj|nikhan|nikhāt|nikhaned|pratim|puttal|phalak|vastr)")
HOSTILE = re.compile(r"(uccāṭ|uccāṭ|māraṇ|mārayet|vidveṣ|stambh|staṃbh|abhicār|śatru|ripu)")
W_CTX, W_ACT = 80, 250


def scan(text):
    f = sites.Flat(text)
    out = []
    hos = [p for p, _ in sites.find(f, HOSTILE, False)]
    for rx, kind in ((ORIENT, "face_down"), (UP, "face_up")):
        pairs, _, _ = _cooc.pair_sites(f, rx, YCTX, W_CTX)
        for p, m, (bp, bm) in pairs:
            out.append(_cooc.site_dict(f, p, KEY, kind, match=m.group(0), ctx_word=bm.group(0),
                                       hostile_near=sites.near(p, hos, W_ACT) is not None))
    return sorted(out, key=lambda h: h["pos"])


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    rng = sites.text_rng(seed, name)
    real, null = _cooc.pair_test(f, ORIENT, YCTX, W_CTX, reps, rng)
    down = [p for p, _, _ in _cooc.pair_sites(f, ORIENT, YCTX, W_CTX)[0]]
    up = [p for p, _, _ in _cooc.pair_sites(f, UP, YCTX, W_CTX)[0]]
    hos = [p for p, _ in sites.find(f, HOSTILE, False)]
    n = len(f)
    return {"sites": {"real": real, "null": null},
            "down_hostile": {"real": sites.cooc_count(down, hos, W_ACT),
                             "null": sites.shift_null(down, hos, W_ACT, n, reps, rng)},
            "up_hostile": {"real": sites.cooc_count(up, hos, W_ACT),
                           "null": sites.shift_null(up, hos, W_ACT, n, reps, rng)}}
