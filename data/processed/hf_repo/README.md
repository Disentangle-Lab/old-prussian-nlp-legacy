---
license: cc-by-4.0
task_categories:
  - text-generation
  - translation
language:
  - prg
tags:
  - old-prussian
  - baltic
  - west-baltic
  - elbing-vocabulary
  - enchiridion
  - extinct-languages
  - low-resource-nlp
  - cldf
  - disentangle-lab
pretty_name: Old Prussian NLP Legacy (prg / prus1238) — v0.1.0
configs:
  - config_name: text
    data_files:
      - split: train
        path: data/text/train.parquet
      - split: test
        path: data/text/test.parquet
  - config_name: annotations
    data_files:
      - split: train
        path: data/annotations/train.parquet
      - split: test
        path: data/annotations/test.parquet
---

# Old Prussian NLP Legacy (`prg` / `prus1238`) — v0.1.0

Multi-layer historical linguistic corpus for **Old Prussian** (extinct West Baltic language), built with Disentangle Lab's reproducible `*-nlp-legacy` architecture.

- **Total license-verified units:** 2406 (`train`: 1725, `test`: 681)
- **Dialects (isolated across splits):** pomesanian, samland
- **Primary Public Domain sources:**
  1. Erich Berneker (1896), *Die preussische Sprache*: Elbing Vocabulary (c. 1300–1400, Pomesanian), First & Second Catechisms (1545, Samland), Enchiridion / Third Catechism (1561, Samland).
  2. Reinhold Trautmann (1910), *Die altpreussischen Sprachdenkmäler* — *Wörterbuch* (pp. 295–466).
- **Code License:** Apache-2.0
- **Data / Annotation License:** Public Domain primary texts; CC-BY-4.0 Disentangle Lab curation and morphological segmentation.
