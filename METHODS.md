# Methods: the registered concealment methods

The package has two layers. The **engine** (`sanskrit_mantra_codes.engine`) has an encode / decode pair for every one
of the 37 registered methods (`src/sanskrit_mantra_codes/data/cipher_methods.csv`), used by the readers and the
composer; `python -m sanskrit_mantra_codes.engine.bench.p1_roundtrip` checks that each one decodes what it encodes. The
engine also holds one helper not in the registry, `letter_graha_gem` (letters grouped by planet and gem), which is not
benchmarked. The **toolkit** (`sanskrit_mantra_codes.methods`, `.scanners` and the decode pipeline in `decode.py`) has
one module per method for searching e-texts; it covers 34 of the 37 methods (the three added later,
`slesa_multireading`, `dispersal_antaranatara` and `grammar_metalanguage`, are in the engine only). Definitions are
cited, not quoted. More detail on each method is in the docstring of its toolkit module (`methods/<key>.py`).

Column meanings:
- **Toolkit**: yes = encode and/or decode implemented in the toolkit module; partial = only part of the method (named
  in the status); no = not implemented in the toolkit (the engine may still implement it).
- **Scanner**: does a corpus scanner exist for the method? "new" = added in 0.1.0 (13 methods); 21 had one before.
- **Toolkit scanner**: what `scan` in the module does.

Terms used below:
- **positive control**: planted examples that a scanner must find, to show it works.
- **null**: the same count made on text in which the pattern has been broken on purpose; a real signal must beat it.
- **circular shift**: one word list is slid against the other, so their counts stay the same but their co-location is
  broken.
- **label permutation**: which label goes with which item is shuffled (for example which act goes with which colour).
- **key permutation**: the code table's letters are shuffled among its words.
- **z >= 4**: the real count is at least four standard deviations above the shuffled counts.
- **trigram model**: a table of how often each three-letter sequence occurs in ordinary Sanskrit, used to reject
  readings that are not Sanskrit-like.

Figures marked "(research corpus)" come from runs over a corpus of e-texts that is not part of this package and cannot
be reproduced from it.

## Summary

- 33 toolkit modules (dhātu has none: it is a table lookup inside the decode pipeline and an engine method).
- Every one of the 34 toolkit methods except `atbash` and `dhatu` has a standalone scanner.
- Three methods are physical (face-down placement, pigment colour, pigment substance): they have no encode / decode in
  the toolkit, since a physical choice leaves no trace in a text; the engine models them as labels (intent ->
  orientation, colour or substance) so that they can be encoded and decoded.
- Many scanners report attestation (the text names the method), not covert instances. That is stated per row.
- The code tables the scanners use ship in `data/cipher_entries.csv` and `data/mantra_codes.sqlite` (licences in
  `data/LICENSES.md`); pass one table to a scanner as a dict, for example `sanskrit_mantra_codes.db.load_codebook(db.default_db()).trad_tables["varnaushadhi"]` (tables are keyed by the `key` column of `traditions.csv`).

## Table

| key | toolkit | scanner | toolkit scanner | primary-source definition | status |
|---|---|---|---|---|---|
| `mantroddhara` | yes (codebook decode; the code tables ship in `data/`) | yes (key-free presence screen) | presence features (`scanners/presence.py`); a screen, not a decoder | Tantrābhidhāna (Tantrik Texts I, ed. Avalon (J. Woodroffe) 1913); Agni Purāṇa ch. 316; Uddhārakośa; Svacchanda-tantra commentary | Decode uses the shipped code tables. Presence recall 46.3 % (19 of 41 labelled positives; research corpus). |
| `bhutasamkhya` | yes | yes (decode pipeline layer; presence density) | runs of number words per line (toolkit addition) | Word-numerals of jyotiṣa; Āryabhaṭīya commentaries; Sūryasiddhānta | Context-aware lookup. Known limit: `diś` defaults to 10. |
| `bija_compound` | partial (table lookup in decode pipeline; `encode` / `decode` with a caller table) | yes (new) | code-name clusters (3+ in 40 chars) decoded with a caller table; key-permutation test; term-shift null; anṛta / kṛtrima attestation | Devīrahasya / Uddhārakośa compilation | The tables ship: tables 83 and 85 in `data/cipher_entries.csv` (CC BY-NC 4.0). |
| `dhatu` | partial (table lookup in decode pipeline) | yes (decode pipeline layer) | none standalone | Dhātu sub-cipher of the Śrīvidyā lineage | The table ships: table 9 (7 rows). |
| `mithuna` | partial (`extract_couples` reads couple -> letter nyāsa lines; cluster decode with a caller table) | yes (new) | "mithuna" in a letter context (shift null); couple-table extraction from "<letter>ṃ <couple>bhyāṃ namaḥ" lines; couple clusters outside nyāsa lines | Mithuna sub-cipher of the Śrīvidyā lineage | The shipped table (table 10, 5 single names) does not fit the definition; couple series are in the e-texts as nyāsa lists. |
| `atbash` | yes (involution) | yes (decode pipeline layer) | none standalone (`scan` is None) | Śāradātilaka sūrya-kalā system with Rāghavabhaṭṭa's commentary | The alphabet read backwards (first letter for last). Runs inside the decode pipeline on consensus letters. |
| `herb_cipher` | partial (`encode` / `decode` / `assemble` with a caller kośa) | yes (new) | plant clusters (4+ in 40 chars) decoded with the kośa; key-permutation test with a trigram model; term-shift null; varṇauṣadhi attestation | Prapañcasāra 3.53-57 (glossed in the Śrīvidyārṇava) | The kośa ships: table 87 (51 rows, CC BY-NC 4.0). |
| `utkilana` | partial (affix encode / strip) | yes (attestation census) | lines naming utkīlana / niṣkīlana | Devīrahasya Paṭala 5 and 14 | Per-mantra un-sealing tables are not in the package. Attestation only. |
| `samputa` | yes (envelope encode / strip) | yes (attestation census; block census) | lines naming saṃpuṭa in a letter or mantra context | Devīrahasya Paṭala 9; Śāradātilaka vv. 136-140 | Per-deity envelopes are data. Attestation only. |
| `viparita` | yes (involution) | yes (decode pipeline layer; attestation census) | lines naming the reversal in a letter or mantra context | Devīrahasya / Uddhārakośa, citing the Vāmakeśvara-, Uḍḍāmara- and Rudrayāmala-tantras | Covert reversals are read only via the decode pipeline. |
| `katapayadi` | yes | yes (decode pipeline layer; presence load) | known constants (length >= 5) in the word-initial digit string | Kerala kaṭapayādi rule (e.g. Sadratnamālā) | Word-initial reading as in the pipeline. A constant match is a coincidence check. |
| `ordinal_position` | yes (`decode_ordinal`; pipeline word-count layer kept) | yes (new) | ordinal 1-16 within 14 chars of a letter noun; decoded by position; circular-shift null | the Mātṛkārṇanighaṇṭu table (table 92) | Candidates; "third varṇa" can mean caste or colour. |
| `varga_reversal` | yes (involution) | yes (decode pipeline layer; attestation census) | lines naming the operation | Prāṇatoṣiṇī nyāsa ordering citing the Śāradātilaka | |
| `positional_grid` | yes (`encode` / `decode` of varga + ordinal descriptors) | yes (new) | ordinal next to a varga name, svara, or "N-th varga"; letter before / after X; circular-shift null | Svacchanda-tantra vv. 73-75 with Kṣemarāja; Tantrarāja Paṭala 2; Netra-tantra ch. 2 | Explicit addressing, not concealment. The drawn grid of Tantrarāja 2 needs the figure. |
| `asva_krama_traversal` | yes (`knight_path`, `encode` / `decode` along a path, `beam_decode`) | yes (new) | 32- and 64-syllable verse blocks that read the same along a knight Hamiltonian path (turagapada, tour-agnostic search); null: syllables shuffled within each verse block; attestation | Yantracintāmaṇi A7.16 (dyūta-jaya yantra); Agni Purāṇa 342.38 (aśvapadā) | A covert walk that is not self-consistent needs the grid and path. |
| `phonetic_equivalence` | yes (`decode(a, b, class)` merge test) | yes (new) | named letter pair + equivalence word within 40 chars; shift null; relatedness label null | Uddhārakośa (pa / pha equivalence statement) | Attestation only; sites read by hand. |
| `varga_to_ushma_transformation` | yes (rule table `encode` / `decode`) | yes (new) | named ūṣma with a varga name and a semivowel name within 200 chars; rule concordance vs label null; census attestation | Mātṛkācakraviveka, khaṇḍa 4 v. 19 | |
| `adhomukha_orientation` | no (physical placement) | yes (new) | orientation word near a yantra / writing / burial word (shift null); hostile-act association (shift null) | Yantracintāmaṇi (face-down placement); Śāradātilaka commentary (rule stated) | Attestation and rule test only. |
| `color_element_constraint` | no (physical pigment) | yes (new) | colour word near a pigment word; nearest act word; concordance with the registry mapping vs label null | Yantracintāmaṇi (pigment lists) | Mapping holds for 4 of 5 pairs; red -> māraṇa is below chance (research corpus). |
| `pigment_target_doshic` | no (physical ink) | yes (new) | animal or self blood compounds (and genitive forms) with the nearest target word; concordance vs label null; shift null | Yantracintāmaṇi (animal-substrate pigments) | The stated correspondence is tested where texts describe it; no covert instance is claimed. |
| `bhutalipi` | no in the toolkit (attestation only); yes in the engine | yes (attestation census) | lines naming bhūtalipi | Siddhasārasvata via the Śrīvidyārṇava; Prāṇatoṣiṇī | The engine reads 42 letters in nine groups (5, 4, 5, the five stop groups, 3), reordering the letters of each of the five stop groups as "last, first, second, penultimate, third" (variant A), as the Śrīvidyārṇava states (3.3-3.6, Muktabodha M00217 L5003-5013). Variant B (2, 1, 4, 3, 5) matches the Prāṇatoṣiṇī's order for the five stop groups only (kha ka gha ga ṅa ..., M00070 L9666-9671); its other groups differ. |
| `varada_semantic` | partial (`decode(bija, table)` phoneme split with a caller table) | yes (new) | phoneme name + definitional word; 3+ glosses = table; shift null | Varadā-tantra Mantrārthābhidhāna (Tantrābhidhāna, Avalon) | Cannot separate meaning tables from code-name lexicons. |
| `varga_element_constraint` | partial (`decode(word, element_words)` gives the allowed letters) | yes (new) | codebook concordance test of the registry groups (label null); plural element-letter compound attestation | Sva-tantra / Rudrayāmala varṇa-saṃjñā (Tantrābhidhāna) | Registry groups not supported by the code tables (21% concordant; research corpus). |
| `acrostic_extraction` | yes | yes | verse-initial stream vs targets and lexicon, verse-order shuffle null, z >= 4 | Vīrāgama vv. 95-97 | Positive needs z >= 4 and a human reading. Devanagari input is not transliterated here. |
| `vyatyasta_krama` | yes (involution 1-8, 2-4, 3-6, 5-7) | yes | impossible-onset segments that improve under the swap (lexicon optional) | Tantrarāja-tantra 3.55-57; Avalon (J. Woodroffe) edition, 1919, key | Most flagged sites in the research corpus were discussions of the method. |
| `grathana_interleave` | yes | yes | fixed syllable in every 2nd slot, >= 5 periods | Śāradātilaka vv. 136-137; Tantrarāja v. 72; Kubjikāmata 4.32 | |
| `vidarbha_interleave` | yes | yes | fixed pair in every 3rd slot, >= 5 periods | Śāradātilaka v. 138; Tantrarāja v. 72; Kubjikāmata 4.33; Agni Purāṇa 342.32 | |
| `rodhana_enclose` | yes | yes | one bīja three times, evenly spaced, two different segments | Śāradātilaka v. 140; Kubjikāmata 4.32; Netra-tantra commentary | |
| `yoga_pallava_affix` | yes (trivial string operation) | yes (attestation) | lines naming or instructing the affix | Tantrarāja v. 72; Śāradātilaka v. 136; Kubjikāmata 4.32 | No covert signature by construction. |
| `citrabandha_traversal` | partial (gomūtrikā, sarvatobhadra, ardhabhrama signatures) | yes (with attestation) | 32-syllable verse signatures; optional attestation | Agni Purāṇa 342.36-65 | Figures that need a printed diagram (wheel, lotus, weapons) are not covered. |
| `niyama_constrained_alphabet` | yes (detection; inventory decode) | yes | consonant inventory <= 3 on >= 24 akṣaras; palindromic pāda; gomūtrikā pair | Agni Purāṇa 342.32-34 | Candidates, not proof. |
| `cyuta_datta_edit` | partial (edit-distance-1 neighbours; no encode) | yes (attestation) | lines naming the edit forms | Agni Purāṇa 342.22-31 | No covert signature without the intended second reading. |
| `aryabhata_alphanumeral` | yes | yes (with a trigram model) | fully decodable tokens >= 1000, filtered by a trigram model you build | Āryabhaṭīya, Gītikāpāda 2 (Clark 1930; Shukla 1976) | Without a model the scan is mostly noise. |
| `circulant_rotation` | yes | yes | >= 3 bounded distinct rotations of a 4-8 syllable gram within 12 lines | Tirumantiram 920-924 | |

## The scanners added in 0.1.0

Before 0.1.0, 13 registered methods had no corpus scanner: adhomukha_orientation, asva_krama_traversal,
bija_compound, color_element_constraint, herb_cipher, mithuna, ordinal_position, phonetic_equivalence,
pigment_target_doshic, positional_grid, varada_semantic, varga_to_ushma_transformation and varga_element_constraint.

Each now has a scanner with a positive control (planted instances found; for ordinal_position,
adhomukha_orientation, herb_cipher and mithuna the test also runs on text with the spaces removed), a null fitted to
the claim (circular shift, label permutation, key permutation, or syllables shuffled within a verse block) and a
stated sensitivity limit (`tests/test_d2_scanners.py`). Each was also run over a research corpus; those results are not
part of this package. Three of them are physical methods (face-down placement, colour, pigment): their scanners test
the stated correspondence where texts describe it, since a physical choice leaves no covert trace in a text. The
element-word list that `varga_element_constraint` needs and the couple tables for `mithuna` are not shipped; the other tables are (see Summary).
Shared code: `scanners/sites.py` (character-level matching, so unspaced e-texts are covered) and `methods/_positional.py`,
`_cooc.py`, `_table.py`, `_yojana.py`.
