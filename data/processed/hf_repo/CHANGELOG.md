# Changelog

## [0.1.0] - 2026-12-30
### Added
- Reproducible 5-layer computational linguistics pipeline for **Old Prussian** (`prg` / `prus1238`) under **Apache License 2.0**.
- Public Domain connectors for **Elbing Vocabulary** (c. 1300–1400, Pomesanian), **First & Second Catechisms** (1545, Samland), **Enchiridion / Third Catechism** (1561, Samland) via Berneker (1896), and **Trautmann (1910) *Wörterbuch***.
- `LicenseGate` blocking copyrighted modern dictionaries (`maziulis_1988_pezd`).
- Baltic morphological segmenter (`src/normalize/morphology.py`), dialect-isolated splits (`pomesanian` vs `samland`), CLDF v1.0, Parquet/HF bundle, 5-tokenizer MBA probe, stratified probe, GitHub Actions CI, and `pytest` suite.
