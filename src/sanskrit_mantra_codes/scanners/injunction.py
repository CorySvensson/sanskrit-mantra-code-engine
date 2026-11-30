"""Concealment-injunction detector (the repaired instrument, with the nau / nanu fix).

Ported unchanged from an earlier scanner. This is the repaired version;
the earlier `closed_sites()` it replaced is not shipped. A site = a SECRET word and a CONCEAL
word (a gerundive like goptavya / gopanīya, or a token-level negated verb like
"na prakāśayet") within WINDOW lines.

Known limits (found in an audit of the instrument): VERB_STEMS lists only
transmission verbs (reveal, show, give, tell, speak, proclaim, write), so any statement of
the form "all negated verbs found are transmission verbs" is guaranteed by the list and is
not a result. The SECRET and CONCEAL sets overlap (gopanīyam can satisfy both); such sites
are flagged `vacuous`.

Defects fixed in the repair (summary of the original docstring; the corpus examples it quoted
are omitted here because their source e-texts may not be republished):
  1. sign-inverting false positives: `na dadyat` without a word boundary matched the tail of
     any -na / -ṇa / -nā stem ("by X he should give" read as "do not give"); 42.9 % of
     `na X` matches. Fix: the negative particle must be a whole token.
  2. false negatives on the commonest prohibition: the optative (na prakāśayet, na vadet,
     na brūyāt, na likhet ...) and the sandhi form kasyacit were missed. Fix: VERB_STEMS.
  3. the SECRET / CONCEAL conjunction is partly vacuous (one token can satisfy both);
     such sites are now counted and flagged.
  4. no-space transcriptions: the gerundives stay substring-matched so unspaced e-texts
     are still read.
Later fix: `nau` (dual pronoun) and `nanu` (affirmative-interrogative)
removed from the negative tokens.
"""
import re, unicodedata

WINDOW = 10

# "this is secret"
SECRET = re.compile(r"(gupta|gupty|gopya|gopan|rahasya|guhya|nigudha)")

# "never reveal it" -- GERUNDIVE channel. Substring-safe: no ordinary Sanskrit word contains these
# accidentally, and substring matching is what keeps the no-space transcriptions (defect 4) alive.
GERUND = re.compile(r"(goptavy|gopaniy|gopitavy|guhaniy|guhitavy|nigopy|samgopy|"
                    r"(prayatnena|yatnena|susa\w{0,3})\s*gopy)")

# "never reveal it" -- NEGATED-VERB channel, matched at TOKEN level (kills defect 1).
# The negative particle must BE a token. The sandhi-glued pronominal forms (yat+na -> yanna,
# tat+na -> tanna) are whitelisted explicitly rather than by a lookbehind, because a lookbehind that
# admitted any "-nna" would re-admit anna ("food": "annaṃ deyam" = food IS TO BE GIVEN), prasanna,
# bhinna, utpanna ... i.e. it would rebuild defect 1 in a new costume.
# FIX: `nau` and `nanu` REMOVED.
#   nau  = the Sanskrit DUAL PRONOUN, "us two". It is not a negative at all. It made
#          "iti NAU KATHITAM sarvam" ("thus all HAS BEEN TOLD BY US TWO" -- a DISCLOSURE)
#          count as a PROHIBITION on telling. 1 site; the same sign-inversion class as defect 1.
#   nanu = "surely / indeed / is it not?" -- an affirmative-interrogative that introduces the
#          PURVAPAKSA (the opponent's objection) in commentarial Sanskrit. It does NOT negate the
#          verb after it: "nanu kathayet" = "but surely he should tell?", the OPPOSITE of a
#          prohibition. It fires 0 times today; removed as a latent inverter, not a live bug.
# Audited: the survivors carry 99.7% of the channel
# (na 90.7% / yanna 3.3% / no 3.0% / naiva 2.7%) and each is a genuine negative.
NEG_TOKENS = {"na", "naiva", "nahi", "no", "maiva", "ma", "yanna", "tanna", "kinna"}
VERB_STEMS = (
    "prakasy", "prakasay", "prakasaniy", "prakasit",          # reveal
    "darsay", "darsy", "darsaniy",                            # show
    "dadyat", "dadya", "deya", "datavy", "pradatavy", "dady",  # give
    "kathay", "kathy", "kathit", "kathaniy",                  # tell
    "vadet", "vaded", "vadey", "vaktavy", "bruyat", "bruya",  # speak
    "kirtay", "kirty", "kirtaniy",                            # proclaim
    "lekhy", "likhet", "likhy",                               # write
    "kasyacid", "kasyacit", "kutracit", "kutrapi",            # "to anyone" / "anywhere"
    "sisyay", "putray", "patniy",                             # not even to pupil / son / wife
)
TOKEN = re.compile(r"[a-z]+")


def fold(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c)).lower()


def is_iast(lines) -> bool:
    s = " ".join(lines[: min(len(lines), 4000)])
    if not s:
        return False
    d = sum(1 for c in unicodedata.normalize("NFD", s) if unicodedata.combining(c))
    e = len(re.findall(r"\b(the|and|of|that|which|with|from|this)\b", s.lower()))
    return d / max(len(s), 1) > 0.012 and e < len(s) / 400


def _neg_verb(window: str):
    """Token-level `na + PROHIBITED-VERB`. Returns the matched pair, or None."""
    toks = TOKEN.findall(window)
    for i, t in enumerate(toks[:-1]):
        if t in NEG_TOKENS:
            nxt = toks[i + 1]
            for stem in VERB_STEMS:
                if nxt.startswith(stem):
                    return f"{t} {nxt}"
    return None


def conceal_match(window: str):
    """Any CONCEAL evidence in the window -> (kind, text) or None."""
    m = GERUND.search(window)
    if m:
        return ("gerundive", m.group(0))
    nv = _neg_verb(window)
    if nv:
        return ("negated_verb", nv)
    return None


def closed_sites_detail(folded):
    """[(line_no, secret, conceal_kind, conceal_text, vacuous)] -- vacuous = the SECRET evidence is the
    SAME TOKEN as the CONCEAL evidence (defect 3), so the conjunction carried no extra information."""
    out = []
    for i in range(len(folded)):
        win = " ".join(folded[i:i + WINDOW])
        s = SECRET.search(win)
        if not s:
            continue
        c = conceal_match(win)
        if not c:
            continue
        if out and i + 1 - out[-1][0] < WINDOW:
            continue
        # vacuous iff EVERY secret hit in the window sits inside a token that is itself a conceal hit
        vac = True
        for sm in SECRET.finditer(win):
            a = win.rfind(" ", 0, sm.start()) + 1
            b = win.find(" ", sm.end())
            tok = win[a: b if b > 0 else len(win)]
            if not GERUND.search(tok):
                vac = False
                break
        out.append((i + 1, s.group(0), c[0], c[1], vac))
    return out


def closed_sites(folded):
    return [r[0] for r in closed_sites_detail(folded)]


def scan(text):
    """Injunction sites in a text (string or (line, text) pairs), folded first."""
    from ..iast import as_lines
    lines = as_lines(text)
    folded = [fold(t) for _, t in lines]
    out = []
    for i, sec, kind, conceal, vac in closed_sites_detail(folded):
        ln = lines[i - 1][0]
        out.append({"method": "concealment_injunction", "line_start": ln,
                    "line_end": lines[min(len(lines), i - 1 + WINDOW) - 1][0],
                    "secret": sec, "conceal_kind": kind, "conceal": conceal, "vacuous": vac})
    return out
