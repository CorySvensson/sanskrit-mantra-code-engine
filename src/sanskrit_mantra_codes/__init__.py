"""sanskrit_mantra_codes: the letter codes and concealment methods described in Sanskrit mantra literature.

Two layers:
  * the method toolkit (this package's top level): one module per registered method (`methods.REGISTRY`) with
    encode / decode / scan, corpus scanners with shuffle nulls (`scanners`), a multi-layer decode pipeline
    (`decode`), a word segmenter for unspaced e-texts (`segment`) and the Śāradātilaka suitability check
    (`suitability`);
  * the engine (`sanskrit_mantra_codes.engine`): executable methods with a round-trip test, a blind decoder and a
    seed-sequence decoder benchmarked on stated-plaintext gold sets with shuffled nulls, and a composer that
    writes metrical, sandhi-correct verse carrying a payload.

The toolkit implements methods and scanners. It makes no claim that any text carries a hidden message; a scanner
hit is a place to read, checked against a shuffle null.
"""
__version__ = "0.1.0"

from .methods import REGISTRY  # noqa: E402,F401
