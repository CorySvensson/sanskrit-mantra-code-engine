"""The engine: executable concealment methods, blind decoders and a verse composer.

Layers (each a module):
  phon        IAST phonology: phonemes, mātṛkā letters, akṣaras, kaṭapayādi and Āryabhaṭa values
  keys        key store: tradition code tables, small stated keys, learned name tables (data.py loads them)
  methods     every registered method as an encode / decode pair with a sampler (round-trip tested)
  composer    method chains (any substitution method followed by structural methods)
  decoder     blind decoder for a coded bīja phrase (bīja channel, letter channel, structural channel)
  seqdecode   seed-sequence decoder: a coded mantra description -> its seeds in order
  grammar     vidyut services: transliteration, syllable weight, metre, sandhi splits; Śiva-sūtra codes
  sandhi      join two words as printed (vidyut table + the Aṣṭādhyāyī rules it lacks)
  generator   compose a śloka carrying a code-word payload
  acrostic    acrostic, kaṭapayādi and interleave carriers
  numcarrier  bhūtasaṃkhyā number carrier
  verse       meaningful verse templates checked for metre, lexicon and hidden layers
  gold        the frozen benchmark sets
  bench/      the benchmark scripts (P1, P3, holdouts, P4, P5)
"""
