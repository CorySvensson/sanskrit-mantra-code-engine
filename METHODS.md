# Methods: the registered concealment methods

The toolkit table below covers the 34 methods registered when the toolkit was built (2026-11-22). The engine's
registry (`src/sanskrit_mantra_codes/data/cipher_methods.csv`) has 37: the three added later
(`slesa_multireading`, `dispersal_antaranatara`, `grammar_metalanguage`) are implemented only in the engine
(`sanskrit_mantra_codes.engine.methods`), where every one of the 37 has an encode / decode pair and a round-trip
test (benchmark P1). Definitions are cited, not quoted.

Column meanings:
- **Toolkit**: yes = encode and/or decode implemented in this package; partial = only part
  of the method (named in the status); no = not implemented.
- **Scanner**: does a corpus-wide scanner exist for the method? "release scanner" = built for this
  release (21 of 34 methods had a scanner before).
- **Toolkit scanner**: what `scan` in this package does.

## Summary

- Modules in the toolkit: 33 (21 earlier, plus 12 new modules; ordinal_position gained its
  scanner in place). No toolkit module: dhātu (table lookup inside the decode pipeline; an engine method).
- 13 new modules or scanners for the methods that had no corpus scanner. Every one of the 13 now has a
  scanner.
- No encode / decode at all (physical methods): adhomukha, color-element, pigment-target.
- Many scanners report attestation (the text names the method), not covert instances.
  That is stated per row.

## Table

| key | toolkit | scanner | toolkit scanner | primary-source definition | status |
|---|---|---|---|---|---|
| `mantroddhara` | yes (codebook decode; no codebook shipped) | yes (key-free presence screen, an earlier scanner script) | presence features (`scanners/presence.py`); a screen, not a decoder | Tantrābhidhāna (Avalon 1913); Agni Purāṇa ch. 316; Uddhārakośa; Svacchanda-tantra commentary | Decode needs a codebook from the dataset. Presence recall 46.3 % (19 of 41 labelled positives). |
| `bhutasamkhya` | yes | yes (decode pipeline layer; presence density) | runs of number words per line (toolkit addition) | Word-numerals of jyotiṣa; Āryabhaṭīya commentaries; Sūryasiddhānta | Context-aware lookup. Known limit: `diś` defaults to 10. |
| `bija_compound` | partial (table lookup in decode pipeline; `encode` / `decode` with a caller table) | yes (release scanner) | code-name clusters (3+ in 40 chars) decoded with a caller table; key-permutation test; term-shift null; anṛta / kṛtrima attestation | Devīrahasya / Uddhārakośa compilation | Table is data (Muktabodha), not shipped. |
| `dhatu` | partial (table lookup in decode pipeline) | yes (decode pipeline layer) | none standalone | Dhātu sub-cipher of the Śrīvidyā lineage | Table is data, not shipped. |
| `mithuna` | partial (`extract_couples` reads couple -> letter nyāsa lines; cluster decode with a caller table) | yes (release scanner) | "mithuna" in a letter context (shift null); couple-table extraction from "<letter>ṃ <couple>bhyāṃ namaḥ" lines; couple clusters outside nyāsa lines | Mithuna sub-cipher of the Śrīvidyā lineage | The DB table (3 single deity names) does not fit the definition; couple series are in the corpus as nyāsa lists. See §12. |
| `atbash` | yes (involution) | yes (decode pipeline layer) | none standalone (`scan` is None) | Śāradātilaka sūrya-kalā system with Rāghavabhaṭṭa's commentary | Runs inside the decode pipeline on consensus letters. |
| `herb_cipher` | partial (`encode` / `decode` / `assemble` with a caller kośa) | yes (release scanner) | plant clusters (4+ in 40 chars) decoded with the kośa; key-permutation test with a trigram model; term-shift null; varṇauṣadhi attestation | Prapañcasāra 3.53-57 (glossed in the Śrīvidyārṇava) | Not data-blocked: the kośa is in the corpus and the DB (51 rows). Kośa not shipped (gloss is Muktabodha). See §13. |
| `utkilana` | partial (affix encode / strip) | yes (attestation census) | lines naming utkīlana / niṣkīlana | Devīrahasya Paṭala 5 and 14 | Per-mantra un-sealing table is data, not shipped. Attestation only. |
| `samputa` | yes (envelope encode / strip) | yes (attestation census; block census) | lines naming saṃpuṭa in a letter or mantra context | Devīrahasya Paṭala 9; Śāradātilaka vv. 136-140 | Per-deity envelopes are data. Attestation only. |
| `viparita` | yes (involution) | yes (decode pipeline layer; attestation census) | lines naming the reversal in a letter or mantra context | Devīrahasya / Uddhārakośa, citing the Vāmakeśvara-, Uḍḍāmara- and Rudrayāmala-tantras | Covert reversals are read only via the decode pipeline. |
| `katapayadi` | yes | yes (decode pipeline layer; presence load) | known constants (length >= 5) in the word-initial digit string | Kerala kaṭapayādi rule (e.g. Sadratnamālā) | Word-initial reading as in the pipeline. A constant match is a coincidence check. |
| `ordinal_position` | yes (`decode_ordinal`; pipeline word-count layer kept) | yes (release scanner) | ordinal 1-16 within 14 chars of a letter noun; decoded by position; circular-shift null | man_full tradition  | Candidates; "third varṇa" can mean caste or colour. See §3. |
| `varga_reversal` | yes (involution) | yes (decode pipeline layer; attestation census) | lines naming the operation | Prāṇatoṣiṇī nyāsa ordering citing the Śāradātilaka  | |
| `positional_grid` | yes (`encode` / `decode` of varga + ordinal descriptors) | yes (release scanner) | ordinal next to a varga name, svara, or "N-th varga"; letter before / after X; circular-shift null | Svacchanda-tantra vv. 73-75 with Kṣemarāja; Tantrarāja Paṭala 2; Netra-tantra ch. 2 | Explicit addressing (Class 0). The drawn grid of Tantrarāja 2 needs the figure. See §4. |
| `asva_krama_traversal` | yes (`knight_path`, `encode` / `decode` along a path, `beam_decode`) | yes (release scanner) | 32- and 64-syllable verse blocks that read the same along a knight Hamiltonian path (turagapada, tour-agnostic search); block-shuffle null; attestation | Yantracintāmaṇi A7.16 (dyūta-jaya yantra); Agni Purāṇa 342.38 (aśvapadā) | A covert walk that is not self-consistent needs the grid and path. See §15. |
| `phonetic_equivalence` | yes (`decode(a, b, class)` merge test) | yes (release scanner) | named letter pair + equivalence word within 40 chars; shift null; relatedness label null | Uddhārakośa (pa / pha equivalence statement) | Attestation only; sites read by hand. See §8. |
| `varga_to_ushma_transformation` | yes (rule table `encode` / `decode`) | yes (release scanner) | named ūṣma with a varga name and a semivowel name within 200 chars; rule concordance vs label null; census attestation | Mātṛkācakraviveka, khaṇḍa 4 v. 19 | See §9. |
| `adhomukha_orientation` | no (physical placement) | yes (release scanner) | orientation word near a yantra / writing / burial word (shift null); hostile-act association (shift null) | Yantracintāmaṇi (face-down placement); Śāradātilaka commentary (rule stated) | Attestation and rule test only. See §5. |
| `color_element_constraint` | no (physical pigment) | yes (release scanner) | colour word near a pigment word; nearest act word; concordance with the registry mapping vs label null | Yantracintāmaṇi (pigment lists) | Mapping holds for 4 of 5 pairs; red -> māraṇa is below chance. See §6. |
| `pigment_target_doshic` | no (physical ink) | yes (release scanner) | animal or self blood compounds (and genitive forms) with the nearest target word; concordance vs label null; shift null | Yantracintāmaṇi (animal-substrate pigments) | Tier 3 stands; see §7. |
| `bhutalipi` | partial (attestation only; no decoder) | yes (attestation census) | lines naming bhūtalipi | Siddhasārasvata via the Śrīvidyārṇava; Prāṇatoṣiṇī | Decoder not ported: the project declines to script it without the source table. |
| `varada_semantic` | partial (`decode(bija, table)` phoneme split with a caller table) | yes (release scanner) | phoneme name + definitional word; 3+ glosses = table; shift null | Varadā-tantra Mantrārthābhidhāna (Tantrābhidhāna, Avalon) | Cannot separate meaning tables from code-name lexicons. See §10. |
| `varga_element_constraint` | partial (`decode(word, element_words)` gives the allowed letters) | yes (release scanner; none existed before: the "22 of 34" count was wrong, the true count was 21) | codebook concordance test of the registry groups (label null); plural element-letter compound attestation | Sva-tantra / Rudrayāmala varṇa-saṃjñā (Tantrābhidhāna) | Registry groups not supported by the codebooks (21% concordant); see §11. |
| `acrostic_extraction` | yes | yes (an earlier census script) | verse-initial stream vs targets and lexicon, verse-order shuffle null, z >= 4 | Vīrāgama vv. 95-97 (registry) | Positive needs z >= 4 and a human reading. Devanagari input is not transliterated here. |
| `vyatyasta_krama` | yes (involution 1-8, 2-4, 3-6, 5-7) | yes (an earlier census script) | impossible-onset segments that improve under the swap (lexicon optional) | Tantrarāja-tantra 3.55-57; Woodroffe 1919 edition key | Most flagged sites in the project were method discussion. |
| `grathana_interleave` | yes | yes (an earlier census script) | fixed syllable in every 2nd slot, >= 5 periods | Śāradātilaka vv. 136-137; Tantrarāja v. 72; Kubjikāmata 4.32 | |
| `vidarbha_interleave` | yes | yes (an earlier scanner script M2) | fixed pair in every 3rd slot, >= 5 periods | Śāradātilaka v. 138; Tantrarāja v. 72; Kubjikāmata 4.33; Agni Purāṇa 342.32 | |
| `rodhana_enclose` | yes | yes (an earlier scanner script M3) | one bīja three times, evenly spaced, two different segments | Śāradātilaka v. 140; Kubjikāmata 4.32; Netra-tantra commentary | |
| `yoga_pallava_affix` | yes (trivial string operation) | yes (attestation, M6) | lines naming or instructing the affix | Tantrarāja v. 72; Śāradātilaka v. 136; Kubjikāmata 4.32 | No covert signature by construction. |
| `citrabandha_traversal` | partial (gomūtrikā, sarvatobhadra, ardhabhrama signatures) | yes (M4; an earlier scanner script; attestation) | 32-syllable verse signatures; optional attestation | Agni Purāṇa 342.36-65 | Figures that need a printed diagram (wheel, lotus, weapons) are not covered. |
| `niyama_constrained_alphabet` | yes (detection; inventory decode) | yes (an earlier census script) | consonant inventory <= 3 on >= 24 akṣaras; palindromic pāda; gomūtrikā pair | Agni Purāṇa 342.32-34 | Candidates, not proof. |
| `cyuta_datta_edit` | partial (edit-distance-1 neighbours; no encode) | yes (attestation, M6) | lines naming the edit forms | Agni Purāṇa 342.22-31 | No covert signature without the intended second reading. |
| `aryabhata_alphanumeral` | yes | yes (M5, with trigram model) | fully decodable tokens >= 1000, filtered by a trigram model you build | Āryabhaṭīya, Gītikāpāda 2 (Clark 1930; Shukla 1976) | Without a model the scan is mostly noise. |
| `circulant_rotation` | yes | yes (an earlier census script) | >= 3 bounded distinct rotations of a 4-8 syllable gram within 12 lines | Tirumantiram 920-924 | |

## The scanners added for this release

Before this release, 13 registered methods had no corpus scanner: adhomukha_orientation,
asva_krama_traversal, bija_compound, color_element_constraint, herb_cipher, mithuna,
ordinal_position, phonetic_equivalence, pigment_target_doshic, positional_grid, varada_semantic,
varga_to_ushma_transformation, and varga_element_constraint.

Each now has a toolkit scanner with a positive control (planted instances found in spaced and
de-spaced text), a null fitted to the claim (circular shift, label permutation, key permutation
or block shuffle) and a stated sensitivity limit, and each was run over a research corpus (those results are not
part of this release). Three of them are physical methods
(adhomukha, colour, pigment): their scanners test the stated correspondence where texts describe
it, since a physical choice leaves no covert trace in a text. Tables the scanners need (herb kośa,
bīja code-names, couple series, element words) are data: pass them in; they are not shipped.
Shared code: `scanners/sites.py` (character-level matching, so unspaced e-texts are covered) and
`methods/_positional.py`, `_cooc.py`, `_table.py`.
