"""One module per implemented concealment method.

Common interface (every module):
  KEY          registry key (matches the method registry `cipher_methods.key`)
  NAME         registry name
  HAS_SCANNER  True if `scan` is available
  encode(...)  or None where the method defines no encoding step here
  decode(...)  or None where no decoder is implemented
  scan(text)   -> list of hit dicts (each has 'method', 'line_start', 'line_end'), or None
  null_test(text, reps, seed, name)  (D2 modules) -> {statistic: {'real': n, 'null': [n..] or None}}
               the method's own null (circular shift, label permutation or block shuffle)
`text` is a string or a list of (line_number, line_text) pairs.
The module docstring cites the primary source that defines the method and names the
project script the code was ported from.
"""
from importlib import import_module

MODULES = (
    "katapayadi", "bhutasamkhya", "atbash", "viparita", "varga_reversal", "ordinal_position",
    "mantroddhara", "circulant_rotation", "grathana_interleave", "vidarbha_interleave",
    "rodhana_enclose", "yoga_pallava_affix", "samputa", "utkilana", "citrabandha_traversal",
    "niyama_constrained_alphabet", "cyuta_datta_edit", "aryabhata_alphanumeral",
    "acrostic_extraction", "vyatyasta_krama", "bhutalipi",
    # D2: scanners for the methods that had none
    "positional_grid", "adhomukha_orientation", "color_element_constraint", "pigment_target_doshic",
    "phonetic_equivalence", "varga_to_ushma_transformation", "varada_semantic",
    "varga_element_constraint", "herb_cipher", "bija_compound", "mithuna", "asva_krama_traversal",
)

REGISTRY = {}
for _m in MODULES:
    _mod = import_module(f"{__name__}.{_m}")
    REGISTRY[_mod.KEY] = _mod
