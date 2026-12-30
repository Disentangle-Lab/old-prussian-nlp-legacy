# Old Prussian NLP Legacy (`prg` / `prus1238`) — v0.1.0

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

Reproducible computational linguistics pipeline for **Old Prussian** (*Prūsiskan*; West Baltic; ISO 639-3: `prg`, Glottocode: `prus1238`), built on Disentangle Lab's `ainu-nlp-legacy` architecture.

## Primary Public Domain Monuments
- **Elbing German-Prussian Vocabulary** (c. 1300–1400, Pomesanian dialect) — via Erich Berneker (1896).
- **First & Second Catechisms** (1545, Samland dialect) — via Erich Berneker (1896).
- **Enchiridion / Third Catechism** (1561, Abel Will, Samland dialect) — via Erich Berneker (1896).
- **Trautmann (1910) *Wörterbuch*** (*Die altpreussischen Sprachdenkmäler*, pp. 295–466) — Pomesanian & Samland lexicon with inflectional tags.

## Quickstart

```bash
python -m src.database.build_db
python -m src.evaluation.splits_and_stats
python -m src.dataset.build_cldf
python -m src.dataset.build_parquet
python -m src.evaluation.tokenization_probe
python -m src.evaluation.stratified_probe
pytest
```

## License
- **Code & pipeline:** **Apache License 2.0** ([`LICENSE`](LICENSE)).
- **Primary texts & annotations:** Public Domain primary texts; CC-BY-4.0 Disentangle Lab curation (see [`config/sources_catalog.json`](config/sources_catalog.json)).
