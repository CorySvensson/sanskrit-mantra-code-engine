"""Attestation scanners: lines that NAME a concealment operation.

Two pattern sets, ported unchanged:
  * CENSUS (TERM / CTX / EXCL / SPECIFIC) from an earlier scanner script.
    A method term counts only on a line that also carries a letter / mantra / writing token,
    unless the term is specific enough by itself. Generic senses are excluded
    (vyatyastāṅgulī is a crossed-finger mudrā; sampuṭa is also a gem casket).
  * ATTEST from an earlier scanner script (M6): the instruction-form methods
    (cyuta/datta edits, yoga/pallava affixes, citrabandha figure names, the yojanā names).

An attestation hit says the text talks about the method. It is not a covert instance.
"""
import re

from ..iast import NORM, as_lines

# cipher-context tokens: a line is a CIPHER-context if it also contains one of these
CTX = re.compile(r"akṣar|varṇa|bīj|mantr|likh|kūṭa|mātṛk|uddhār", re.I)
# exclusions per method (generic-sense killers) applied to the matched line
EXCL = {
    "vyatyasta_krama": re.compile(r"aṅgul|mudr", re.I),      # vyatyastāṅgulī = crossed-finger mudrā
    "samputa":         re.compile(r"ratna|maṇi|gem|puṭikā|bhāṇḍa", re.I),  # gem/vessel casket
}
# method term (matched per line; must ALSO satisfy CTX and not EXCL)
TERM = {
    "viparita":        re.compile(r"viparīt|viloma|pratilom|vyutkram", re.I),
    "vyatyasta_krama": re.compile(r"vyatyast|vyatyāsa|vyākul|gūḍhakram|nihnav", re.I),
    "samputa":         re.compile(r"sampuṭ|saṃpuṭ", re.I),
    "utkilana":        re.compile(r"utkīl|niṣkīl", re.I),
    "asva_krama":      re.compile(r"aśvakram|aśvagat|aśvapad|turagapad|turagagat|hayakram", re.I),
    "bhutalipi":       re.compile(r"bhūtalipi", re.I),
    "acrostic":        re.compile(r"ādyakṣar|prathamākṣar|ādyākṣar|ādyavarṇ", re.I),
    "varga_to_ushma":  re.compile(r"varg.{0,12}ūṣm|ūṣm.{0,12}varga", re.I),
    "varga_reversal":  re.compile(r"vargavyaty|vargaviparyay|vargaparivart", re.I),
}
# these are inherently specific -> skip the CTX requirement (their names aren't ordinary words)
SPECIFIC = {"utkilana", "bhutalipi", "asva_krama", "varga_to_ushma", "varga_reversal"}

ATTEST = {
    "cyuta_datta": r"cyut[aā]kṣar|cyutadatt|binducyut|visargacyut|mātrācyut|dattākṣar|akṣaracyut",
    "yoga_pallava": r"pallavit|pallav[aā]kār|yogapallav|pallavaṃ|nāmādau mantr|nāmānte mantr|mantrādau nām",
    "citrabandha": r"gomūtrik|cakrabandh|padmabandh|murajabandh|ardhabhram|turagapad|sarvatobhadr[oa]'?yam|"
                   r"citrabandh|bandhacitr|ekākṣar[aā]ḥ? ?(śloka|pād)|dvyakṣar[oa]'?yam",
    "grathana_vidarbha_rodhana": r"grathit|grathan|vidarbh|rodhan|grast[aā] ?(nām|mantr)",
}
ATTEST_RE = {k: re.compile(v) for k, v in ATTEST.items()}


def census_line(line, term_key):
    """True if `line` attests TERM[term_key] under the census rules."""
    rx = TERM[term_key]
    if not rx.search(line):
        return False
    if term_key not in SPECIFIC and not CTX.search(line):
        return False
    if term_key in EXCL and EXCL[term_key].search(line):
        return False
    return True


def census_scan(text, term_key, method_key=None):
    """All lines attesting `term_key` (census rules). Returns hit dicts."""
    out = []
    for ln, t in as_lines(text):
        low = t.lower().translate(NORM)
        if census_line(low, term_key):
            m = TERM[term_key].search(low)
            out.append({"method": method_key or term_key, "kind": "attestation",
                        "match": m.group(0), "line_start": ln, "line_end": ln,
                        "text": t.strip()[:240]})
    return out


def attest_scan(text, kinds=None, method_key=None):
    """M6 attestation grep. `kinds` limits the ATTEST keys used (default: all)."""
    out = []
    for ln, t in as_lines(text):
        low = t.lower().translate(NORM)
        for k, rx in ATTEST_RE.items():
            if kinds and k not in kinds:
                continue
            m = rx.search(low)
            if m:
                out.append({"method": method_key or k, "kind": k, "match": m.group(0),
                            "line_start": ln, "line_end": ln, "text": t.strip()[:240]})
    return out
