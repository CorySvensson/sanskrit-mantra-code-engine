"""Pigment-target doṣic cipher (registry key: pigment_target_doshic). A stated
correspondence, tested where texts describe it; no covert instance is claimed.

Definition (registry, Yantracintāmaṇi A1.9, A1.22, A1.16): the animal whose blood is used as
ink names the defect targeted: donkey blood (khara-rakta) -> stupidity / delusion (mohana),
horse blood (turaga-rakta) -> pride (mardana of the proud), one's own blood (sva-rakta) ->
binding to the operator (vaśya). The registry asks for cross-text validation before T2.

The ink is physical, so there is no covert signature in a text. The D2 scanner is the
cross-text check the registry asks for:
  site   an animal-or-self word compounded with a blood word (rakta, rudhira, śoṇita, asṛk),
         e.g. kharaśoṇita, svarakta, or in the genitive with an optional particle
         ("turagasya ca raktena", "gardabhasya tu raktena", the Yantracintāmaṇi forms)
  act    the nearest target word within 250 characters: mohana group (mohana, jaḍa, mūka,
         stambhana), pride group (mardana, darpa, garva), binding group (vaśya, ākarṣaṇa)
  test   concordance with the registry triple (donkey -> mohana, horse -> pride, self ->
         binding) against a label null (target labels permuted among sites), plus the site
         count against a circular-shift null of the blood words.
Limits: three registry instances; the corpus may be too small for the test to have power.
Other animals are reported (class "other") but not scored. Character level.
"""
import re

from ..scanners import sites
from . import _cooc

KEY = "pigment_target_doshic"
NAME = "Pigment-target doṣic cipher (animal-substrate → target-defect class)"
HAS_SCANNER = True
encode = None
decode = None

ANIMAL = {"donkey": re.compile(r"^(khar|gardabh|rāsabh)"),
          "horse": re.compile(r"^(turag|turaṅg|turaṃg|aśv|haya|vāji)"),
          "self": re.compile(r"^(sva|ātma|nij)")}
BLOOD_C = r"(?:rakt|rudhir|śoṇit|asṛ[kgṅ])"
SITE_RE = re.compile(r"(khar|gardabh|rāsabh|turag|turaṅg|turaṃg|aśv|haya|vāji|sva|ātma|nij|mahiṣ|kāk|ulūk|"
                     r"śvān|kukkur|mārjār|gṛdhr|sarp|chāg|nar|mānuṣ|mṛg|gaj|uṣṭr|vānar|markaṭ)"
                     r"(?:[aā]|asya\s?(?:ca|tu|api|vā)?\s?)?" + BLOOD_C)
BLOOD_RE = re.compile(BLOOD_C)
TARGET = {"mohana": re.compile(r"(mohan|jaḍ|mūk|stambh|staṃbh)"),
          "pride": re.compile(r"(mardan|darp|garv)"),
          "binding": re.compile(r"(vaśy|vaśīk|ākarṣ)")}
TARGET_RE = re.compile("|".join(r.pattern for r in TARGET.values()))
RULE = {("donkey", "mohana"), ("horse", "pride"), ("self", "binding")}
W_ACT = 250


def _pairs(f):
    tg = sites.find(f, TARGET_RE, False)
    tpos = [p for p, _ in tg]
    out = []
    for p, m in sites.find(f, SITE_RE):
        an = _cooc.label_of(m.group(0), ANIMAL) or "other"
        j = sites.near(p, tpos, W_ACT)
        out.append((p, m.group(0), an, _cooc.label_of(tg[j][1].group(0), TARGET) if j is not None else None))
    return out


def scan(text):
    f = sites.Flat(text)
    return [_cooc.site_dict(f, p, KEY, "animal_blood", match=w, animal=a, target=t,
                            concordant=(a, t) in RULE) for p, w, a, t in _pairs(f)]


def null_test(text, reps=100, seed=0, name=""):
    f = sites.Flat(text)
    rng = sites.text_rng(seed, name)
    pairs = _pairs(f)
    scored = [(a, t) for _, _, a, t in pairs if a != "other" and t]
    conc, conc_null = _cooc.concordance_test(scored, RULE, reps, rng)
    spos = [p for p, _, _, _ in pairs]
    tpos = [p for p, _ in sites.find(f, TARGET_RE, False)]
    return {"sites_near_target": {"real": sites.cooc_count(spos, tpos, W_ACT),
                                  "null": sites.shift_null(spos, tpos, W_ACT, len(f), reps, rng)},
            "concordant": {"real": conc, "null": conc_null}}
