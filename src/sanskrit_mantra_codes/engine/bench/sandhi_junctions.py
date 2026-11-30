#!/usr/bin/env python3
"""Junction-by-junction comparison of the engine's sandhi (join2) with DCS printed forms.
One record per junction, used by the P4 boundary benchmark (p4_boundary.py). Needs vidyut and a DCS checkout.

A junction is the meeting of two un-sandhied words. Two kinds:
  inner: both words sit inside one printed token (compound or fused words); scored by chain-joining the token's
         words and comparing all but the token's last 2 letters (those belong to the next junction).
  space: the words sit in adjacent printed tokens; scored on the last <=3 letters of the left token and the first
         letter of the right token.
Classes for a junction the engine does NOT reproduce:
  U  unannotated: DCS has no un-sandhied form (mostly seed syllables).
  D  DCS form difference: the printed word differs from DCS's un-sandhied word beyond its last 2 letters.
  M  mantra unit printed unjoined (one side is a seed syllable or mantra word).
  H  hiatus: printed exactly as the plain un-joined words although the grammar requires a join.
  X  other: printed with a join that is neither the engine's nor no join.
  P  at a verse-line (pāda) break: editions often leave sandhi unapplied there (H or X at a pāda break).
  C  in a chapter colophon (iti ... adhyāyaḥ): printed unjoined by editorial habit.
  O  spelling convention of the edition: n unassimilated before a palatal, ch undoubled after a short vowel, ṃ for m
     before a vowel.
"""
import re
VOWELS = set("aAiIuUfFxXeEoO")
def syl(t): return sum(ch in VOWELS for ch in t)
def key(w):
    """the part of a word that sandhi cannot touch: drop the first letter (a previous junction may change it) and the
    last letter (two for -aH, which becomes o)."""
    w = norm(w).replace("R", "n"); return w[1:-2] if w.endswith(("aH", "as")) else w[1:-1]   # -aH/-as -> -o; ṇ/n: DCS spelling
COLOPHON = re.compile(r"adhyāy|'dhyāy|samāpt|paṭala|paricchedaḥ|sargaḥ$", re.I)
import glob, re
from .. import grammar as G
from ..sandhi import join2, is_pragrhya
from ..corpora import dcs_root
class W(str):
    """an un-sandhied word carrying its pragṛhya flag (from DCS morphology)."""
    prag = False

def sl(s): return re.sub(r"[\s'’]", "", G.slp1(s.replace("ṁ", "ṃ")))
STOPS = "kKgGcCjJwWqQtTdDpPbB"
def norm(t):
    t = re.sub(r"[Hsz](?=[Szs])|S(?=S)", "H", t)                 # 8.3.36 option: visarga before a sibilant
    t = re.sub(r"(?<=[AIUFXeEoO])cC", "C", t)                     # 6.1.75-76: ch doubled after a long vowel at a word end (optional)
    t = re.sub(r"(?<=[cYkKgGwWqQtTdDpPbB])C", "S", t)            # 8.4.63 option after any stop: ś -> ch (fold BEFORE the
                                                                 # nasal rule, which would otherwise hide the ñ:
    t = re.sub(r"[MNYRnm](?=[" + STOPS + "NYRnm])", "&", t)      # anusvara = class nasal before a stop or nasal (8.4.59 option)
    return t.replace("~", "M")                                   # candrabindu (8.4.60 nasal l) printed as anusvara

# DCS gives the enclitic base (te, me, vaH, naH, tvA, mA) for printed full forms (tava/tuByam, mama/mahyam, ...):
ENCLITIC = {"te": "te", "me": "me", "vaH": "vaH", "naH": "naH", "tvA": "tvA", "mA": "mA", "vAm": "vAm", "nO": "nO"}
FULL = {"te": ("tava", "tuByam", "tvayA"), "me": ("mama", "mahyam", "mayA"), "vaH": ("yuzmAkam", "yuzmAkaM", "yuzmaByam", "yUyam", "yuzmAn"),
        "naH": ("asmAkam", "asmAkaM", "asmaByam", "vayam", "smAkam", "smAkaM", "asmAn"), "tvA": ("tvAm", "tvAM"), "mA": ("mAm", "mAM"),
        "vAm": ("yuvayoH", "yuvAByAm"), "nO": ("AvayoH", "AvAByAm")}
FULL["te"] += ("tav",); FULL["me"] += ("mahyaM",)   # tav- before a vowel joins (tavedAnIm, taveti)
MANTRA = {"om", "oM", "Um", "UM", "svAhA", "namaH", "nama", "huM", "hum", "Paw", "vazaw", "vOzaw", "svaDA", "hrIM", "SrIM", "klIM",
          "EM", "aiM", "hUM", "kzO", "hraM", "hrAM", "hrUM", "hrEM", "hrOM", "hraH", "jaH"}
def is_mantra(w):
    """mantra word or seed-syllable shape: up to 5 letters ending in anusvara (hrIM, kzaM, glOM)."""
    return w in MANTRA or (len(w) <= 5 and w.endswith("M"))

def iter_sentences(books, limit=None):
    """yield dict(book, file, chapter, sent_id, text, toks); toks = [(printed_token, [unsandhied slp1 words])]"""
    n = 0
    for book in books:
        for fp in sorted(glob.glob(f"{dcs_root()}/{book}/*.conllu")):
            chap = None; cur = None
            def flush():
                nonlocal n
                if cur and cur["toks"] and not cur["bad"]:
                    n += 1; return True
                return False
            for line in open(fp, encoding="utf-8"):
                if line.startswith("## chapter:"): chap = line.split(":", 1)[1].strip()
                elif line.startswith("# text ="):
                    if flush(): yield cur
                    if limit and n >= limit: return
                    cur = {"book": book, "file": fp.rsplit("/", 1)[1], "chapter": chap, "sent_id": None,
                           "text": line[8:].strip(), "toks": [], "bad": "[" in line, "rng": None}
                elif line.startswith("# sent_id =") and cur: cur["sent_id"] = line.split("=", 1)[1].strip()
                elif cur and line and line[0].isdigit() and "\t" in line:
                    f = line.split("\t")
                    if "-" in f[0]:
                        a, b = map(int, f[0].split("-")); cur["rng"] = [b, f[1], []]; continue
                    m = re.search(r"Unsandhied=([^|\n]+)", f[9])
                    u = W(G.slp1(m.group(1)) if m else "_"); u.prag = is_pragrhya(u, "Number=Dual" in f[5] + f[9])
                    r = cur["rng"]
                    if r and int(f[0]) <= r[0]:
                        r[2].append(u)
                        if int(f[0]) == r[0]: cur["toks"].append((r[1], r[2])); cur["rng"] = None
                    else: cur["toks"].append((f[1], [u]))
            if flush(): yield cur
            if limit and n >= limit: return

def fin(w):
    c = w[-1:]
    return "visarga" if c == "H" else "m" if c == "m" else "vowel" if c in "aAiIuUfFeEoO" else "consonant"

def junctions(toks, text=""):
    """yield dict(kind, idx, left, right, pl, pr, out, ok, okn, cls, pada) for every junction of one sentence."""
    colo = bool(COLOPHON.search(text)); cum = 0
    for rec in _junctions(toks):
        if rec["cls"] in ("H", "X"):
            if colo: rec["cls"] = "C"
            elif rec.get("pada"): rec["cls"] = "P"
        yield rec
def _junctions(toks):
    cum = 0
    for k, (surf, ws) in enumerate(toks):
        cum += syl(norm(sl(surf)))
        if len(ws) > 1:
            P = norm(sl(surf)); elided = surf[:1] in "'’"
            for i in range(1, len(ws)):
                L, R = ws[i - 1], ws[i]
                rec = {"kind": "inner", "idx": k, "left": L, "right": R, "pl": surf, "pr": surf}
                if "_" in (L, R): rec.update(ok=False, okn=False, cls="U", out=""); yield rec; continue
                Pn = P.replace("R", "n")
                if (len(key(L)) >= 2 and key(L) not in Pn) or (len(key(R)) >= 2 and key(R) not in Pn):
                    rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue
                # score each inner junction on a LOCAL window (3 letters before, 1 after) so one earlier
                # mismatch in a long compound does not cascade into every later junction of the token.
                if (L in ENCLITIC and any(f in Pn for f in FULL[L])) or (R in ENCLITIC and any(f in Pn for f in FULL[R])):
                    rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue      # DCS enclitic base for a full form
                if len(L) >= 2 and len(R) >= 3 and R[:1] not in VOWELS and (norm(L[:-1] + "A" + R[:3]).replace("R", "n") in Pn) and norm(L + R[:3]).replace("R", "n") not in Pn:
                    rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue      # DCS dropped an augment/prefix a-/ā- (nāma abhavat)
                if len(L) == 1 and i > 1 and norm(R)[:3].replace("R", "n") in Pn:     # one-letter word absorbed by the previous junction
                    rec.update(ok=True, okn=False, out=L + R, cls=None); yield rec; continue
                j = join2(L, R, getattr(L, "prag", False)).replace(" ", "").replace("'", "")
                J = norm(j).replace("R", "n"); C = norm(L + R).replace("R", "n"); nl = len(norm(L))
                st = max(1 if (i > 1 or elided) else 0, nl - 3)
                ok = J[st:nl + 1] in Pn; okn = C[st:nl + 1] in Pn
                # 8.3.101 hrasvāt tādau taddhite: s after i/u becomes ṣ before a t-initial taddhita (dhanuṣ-ṭva, āyuṣ-ṭva)
                if not ok and L[-2:] in ("iH", "uH", "is", "us") and R[:2] in ("tv", "tA") and (norm(L[:-1]) + "zw").replace("R", "n") in Pn: ok = True
                if not ok and okn and R[:1] in "fF" and L[-1:] in "aA": ok = True    # 6.1.128 ṛty akaḥ inside compounds too
                rec.update(ok=ok, okn=okn, out=j, cls=None if ok else ("H" if okn else ("M" if is_mantra(L) or is_mantra(R) else "X")))
                if not ok and okn and R[:1] == "C" and L[-1:] in "aiufx": rec["cls"] = "O"      # ch undoubled after a short vowel (spelling)
                yield rec
        if k + 1 < len(toks):
            L, R = ws[-1], toks[k + 1][1][0]; nsurf = toks[k + 1][0]
            rec = {"kind": "space/" + fin(L), "idx": k, "left": L, "right": R, "pl": surf, "pr": nsurf, "pada": cum % 8 == 0}
            if "_" in (L, R): rec.update(ok=False, okn=False, cls="U", out=""); yield rec; continue
            Ls, Rs = norm(sl(surf)).replace("R", "n"), norm(sl(nsurf)).replace("R", "n")
            kl = key(L)
            if L in ENCLITIC and not Ls.endswith(ENCLITIC[L]) and any(Ls.endswith(f) for f in FULL[L]):
                rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue
            if L.endswith("jY") and Ls.endswith(("jan", "jaM", "jA", "jaS", "jaH")):          # DCS stem rājñ for printed rājan / rājā
                rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue
            if R in ENCLITIC and any(f.lstrip("a") and Rs.startswith(f.lstrip("a") if nsurf[:1] in "'’" else f) for f in FULL[R]):
                rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue     # right-side enclitic base for a full form
            if len(kl) >= 2 and kl not in Ls.replace("R", "n")[-(len(L) + 1):]:
                rec.update(ok=False, okn=False, cls="D", out=""); yield rec; continue
            raw = join2(L, R, getattr(L, "prag", False)); out = raw.replace("'", "")
            out = out.replace("R", "n")
            if " " in out:
                lx, ry = out.split(" ", 1); lx, ry = norm(lx), norm(ry)
                # never compare the left word's first letter when it shares a printed token (a previous junction may
                # have changed it: hata+ojAH -> hatOjA, jagAma+ekaH -> jagAmEko
                m = min(3, len(Ls), len(lx) - (1 if len(ws) > 1 else 0), len(L) - 1 if len(ws) > 1 else 9)
                left_ok = True if m <= 0 else lx[-m:] == Ls[-m:]          # m<=0: the left word was consumed by the previous junction
                ok = left_ok and (ry[:1] == Rs[:1] or (lx[-1:] in "cYkKgGwWqQtTdDpPbB" and {ry[:1], Rs[:1]} == {"C", "S"}))   # 8.4.63 after any stop
                # -aH/-e/-o + a- elides the a (avagraha). When DCS's right "word" is only a prefix or
                # compound member (a-, ap-), at most one letter survives the elision and the next junction may change
                # it (ap+ja -> abja), so judge by the left side and the printed avagraha.
                if not ok and "'" in raw and len(R) - 1 <= 1 and left_ok and nsurf[:1] in "'’": ok = True
            else:
                ok = (Ls[-3:] + Rs[:1]) in norm(out)
            m = min(3, len(Ls), len(L), len(L) - 1 if len(ws) > 1 else 9)
            okn = norm(L).replace("R", "n")[-m:] == Ls[-m:] and norm(R)[:1] == Rs[:1]
            if not ok and okn and R[:1] in "fF" and L[-1:] in "aA": ok = True      # 6.1.128 ṛty akaḥ: hiatus before ṛ optional
            # DCS gives sa/eza for saH/ezaH: before a- the regular outcome of saH is so ' (so 'smān), not sā-
            if not ok and str(L) in ("sa", "eza") and R[:1] == "a" and Ls.endswith("o") and nsurf[:1] in "'’": ok = True
            # sandhi cannot change a final VOWEL before a consonant (6.1.132 aside): if the engine leaves L as it is but the
            # print ends differently, DCS recorded another form (gender, number, stem), not a break
            if not ok and R[:1] and R[:1] not in VOWELS and L[-1:] in VOWELS and norm(out.split(" ")[0] if " " in out else "") == norm(L) \
                    and Ls[:-1].endswith(norm(L)[1:-1][-2:]) and Ls[-1:] != norm(L)[-1:]:
                rec.update(ok=False, okn=False, cls="D", out=out); yield rec; continue
            # optional rules the engine resolves one way 8.3.19 lopaḥ śākalyasya (tasmai+ā -> tasmāy ā kept);
            # 1.1.16 vocative -o before iti may stay unjoined; 1.1.17 the particle u optionally pragṛhya (atho 'nadat);
            # DCS records saḥ as "sa" before a vowel, where sa + vowel hiatus is the regular outcome of saḥ
            vow = "aAiIuUfFxXeEoO"
            if not ok and R[:1] in vow and ((L[-1:] in "Eo" and Ls.endswith(("Ay", "av"))) or (str(R) == "iti" and L[-1:] == "o" and okn)
                                              or (str(L) == "u" and Ls[-1:] == "o") or (str(L) in ("sa", "eza") and okn)): ok = True
            # final m before a consonant printed as m instead of anusvara (8.3.23): a Roman-script spelling convention of
            # the critical editions (BORI epics, GRETIL e-texts), not a different sound
            if not ok and L[-1:] == "m" and Ls[-1:] == "m" and R[:1] and R[:1] not in "aAiIuUfFxXeEoO" and norm(out).replace(" ", "").find("M") >= 0: ok = True
            rec.update(ok=ok, okn=okn, out=out, cls=None if ok else ("H" if okn else ("M" if is_mantra(L) or is_mantra(R) else "X")))
            if not ok and okn and (is_mantra(L) or is_mantra(R)): rec["cls"] = "M"
            # O = spelling convention of the edition (counted, kept out of the clue pool): n left unassimilated before a
            # palatal (8.4.40), ch not doubled after a short vowel (6.1.73).
            if not ok and okn and ((L[-1:] == "n" and R[:1] in "cCjJS") or (R[:1] == "C" and L[-1:] in "aiufx")): rec["cls"] = "O"
            if not ok and L[-1:] == "m" and Ls[-1:] == "M" and R[:1] in "aAiIuUfFxXeEoO": rec["cls"] = "O"   # ṃ written for m before a vowel
            if not ok and okn and str(R) == "iti": rec["cls"] = "O"
            if not ok and okn and L[-1:] in "Nnn" and L[-2:-1] in "aiufx" and R[:1] in "aAiIuUfFeEoO": rec["cls"] = "O"   # nn printed as n (8.3.32)   # hiatus before a closing iti: editors keep the quoted word whole
            yield rec
