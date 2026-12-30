# Datasheet: Old Prussian NLP Legacy (`prg` / `prus1238`)

## 1. Motivation & Scope
- **Purpose:** Reproducible, license-audited multi-layer historical corpus, Baltic morphological segmenter, and tokenization benchmark for **Old Prussian** (extinct West Baltic language, ISO 639-3: `prg`, Glottocode: `prus1238`), built on Disentangle Lab's `ainu-nlp-legacy` architecture.
- **Creator:** Maria Contreras / Disentangle Lab (2026).

## 2. Five Immutable Linguistic Layers
1. `text_original`: untouched diplomatic transcription from Berneker (1896) or Trautmann (1910).
2. `text_translit`: cleaned NFC diplomatic form.
3. `text_norm`: versioned Unicode NFC normalized surface form (`config/orthography_rules.v1.json`).
4. `morph_seg`: Baltic rule-verified morpheme segmentation (`=` clitics, `-` prefixes/derivational/inflectional affixes) with 100% NFC surface alignment.
5. `gloss`: primary German gloss (`translation_de` + `grammar_note` for inflectional tags & monument references).

## 3. Provenance & License Audit (`LicenseGate`)
| `source_id` | Monument / Edition | Dialect | Period | License | Exported? |
|---|---|---|---|---|---|
| `berneker_1896_elbing` | Elbing Vocabulary (Berneker 1896, pp. 234–245) | Pomesanian | 1300–1400 | Public Domain | Yes |
| `berneker_1896_catechism1` | First Catechism (1545; Berneker 1896) | Samland | 1545 | Public Domain | Yes |
| `berneker_1896_catechism2` | Second Catechism (1545; Berneker 1896) | Samland | 1545 | Public Domain | Yes |
| `berneker_1896_enchiridion` | Enchiridion / Third Catechism (1561; Berneker 1896) | Samland | 1561 | Public Domain | Yes |
| `trautmann_1910_worterbuch` | Trautmann (1910) *Wörterbuch* (pp. 295–466) | Pomesanian / Samland | 1300–1561 | Public Domain | Yes |
| `maziulis_1988_pezd` | Mažiulis (1988–1997) *PEŽ* | Multi | 1988–1997 | **IN COPYRIGHT** | **Blocked** |
