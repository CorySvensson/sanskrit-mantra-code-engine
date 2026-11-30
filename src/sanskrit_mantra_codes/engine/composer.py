"""Engine L3: method chains ("any combination").

A chain is a list of (method_key, params). Encoding applies them left to right; decoding applies
the inverses right to left, carrying every reading forward as a weighted set (beam). Planes:
a substitution step maps letters -> tokens; structural steps act on any token list, so they can be
stacked in any order after it (saṃpuṭa around a vyatyasta-scrambled code-word list, etc.).

  chain_encode(x, chain, k=1)  -> [(y, w)]     top-k cover forms
  chain_decode(y, chain, n=20) -> [(x, w)]     readings, best first
  random_chain(rng)            -> chain        for the property test (test_chains)
"""
import random
from . import methods as M

TOKEN_OPS = ["viparita", "vyatyasta_krama", "samputa", "utkilana", "grathana_interleave", "vidarbha_interleave",
             "rodhana_enclose", "yoga_pallava_affix", "asva_krama_traversal"]
SUBST = ["mantroddhara", "herb_cipher", "dhatu", "mithuna", "atbash", "varga_reversal", "ordinal_position",
         "positional_grid", "bhutalipi", "varga_to_ushma_transformation"]
# blind-decodable parameters per op (what a reader must be told, i.e. the key)
def _sample_params(key, rng):
    m = M.REG[key]; _, p = m.sample(rng); return p

def chain_encode(x, chain, k=1):
    cur = [(x, 1.0)]
    for key, p in chain:
        m = M.REG[key]; nxt = []
        for y, w in cur:
            for y2, w2 in m.encode(y, **p)[:k]: nxt.append((y2, w * w2))
        cur = sorted(nxt, key=lambda t: -t[1])[:k]
    return cur

def chain_decode(y, chain, n=20):
    cur = [(y, 1.0)]
    for key, p in reversed(chain):
        m = M.REG[key]; nxt = []
        for z, w in cur:
            try: outs = m.decode(z, **p)[:n]
            except (ValueError, KeyError, IndexError, TypeError): continue  # a wrong branch fed foreign tokens: prune it
            for z2, w2 in outs: nxt.append((z2, w * w2))
        cur = sorted(nxt, key=lambda t: -t[1])[:n]
    return cur

def random_chain(rng, max_ops=3):
    sub = rng.choice(SUBST); x, p = M.REG[sub].sample(rng)
    chain = [(sub, p)]
    for _ in range(rng.randint(0, max_ops)):
        op = rng.choice(TOKEN_OPS); q = _sample_params(op, rng)
        chain.append((op, q))
    return x, chain

def test_chains(trials=500, seed=3):
    rnd = random.Random(seed); ok = tot = 0; fails = []
    for _ in range(trials):
        x, chain = random_chain(rnd)
        if chain[-1][0] == "asva_krama_traversal" or any(k == "asva_krama_traversal" for k, _ in chain[1:-1]):
            pass
        y = chain_encode(x, chain)[0][0]
        outs = chain_decode(y, chain, n=200)
        m0 = M.REG[chain[0][0]]
        hit = any(m0.same(c, x) for c, _ in outs)
        if not hit and hasattr(m0, "marginals"):
            # substitution layer ambiguous: check per-position recoverability after undoing the structural ops
            z = chain_decode(y, chain[1:], n=5) if len(chain) > 1 else [(y, 1)]
            hit = any(all(any(L == xi for L, _ in mg) for xi, mg in zip(x, m0.marginals(zz, **chain[0][1]))) for zz, _ in z if len(zz) == len(x))
        tot += 1; ok += hit
        if not hit and len(fails) < 5: fails.append((x, [k for k, _ in chain], y))
    return ok, tot, fails

if __name__ == "__main__":
    ok, tot, fails = test_chains()
    print(f"chain round-trip {ok}/{tot}")
    for f in fails: print("  FAIL", f)
