"""Connector for the Elbing German-Prussian Vocabulary (c. 1300-1400) via Berneker (1896, pp. 234-245).

Parses the alternating German -> Old Prussian entries from Berneker (1896)
`berneker_1896_djvu.txt` (lines ~11545-16450), assigning `dialect="pomesanian"`,
`period="1300-1400"`, and grouping into 50-entry thematic documents
(`elbing_1400_sec_01` .. `elbing_1400_sec_16`) for leak-free document-level splits.
"""

from __future__ import annotations

import re
from pathlib import Path

from src.connectors.base import LicenseGate
from src.database.schema import UnitType, OldPrussianUnit
from src.normalize.morphology import segment_old_prussian_word
from src.normalize.orthography import OldPrussianOrthographyNormalizer

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_PATH = REPO_ROOT / "data" / "raw" / "berneker_1896" / "berneker_1896_djvu.txt"

_PAGE_MARKER_RE = re.compile(r"^[—\-]+\s*\d{1,3}\s*[—\-]+$")
_NUM_PREFIX_RE = re.compile(r"^\d{1,3}\s+")
_FOOTNOTE_LINE_RE = re.compile(r"^\d+\s+(?:vgl\.|s\.|l\.|hs\.|lies|aus|nach|zu\s)", re.IGNORECASE)


def _clean_token_line(s: str) -> str:
    s = _NUM_PREFIX_RE.sub("", s.strip())
    s = re.sub(r"\s+", " ", s).strip()
    return s


class Berneker1896ElbingConnector:
    """Parse the Elbing Vocabulary (Pomesanian Old Prussian) from Berneker (1896)."""

    source_id: str = "berneker_1896_elbing"

    def __init__(
        self,
        raw_path: Path = DEFAULT_RAW_PATH,
        normalizer: OldPrussianOrthographyNormalizer | None = None,
    ) -> None:
        self.raw_path = raw_path
        self.normalizer = normalizer or OldPrussianOrthographyNormalizer()
        self.gate = LicenseGate()
        self.meta = self.gate.get(self.source_id)

    def load_units(self) -> list[OldPrussianUnit]:
        if not self.raw_path.exists():
            return []

        lines = self.raw_path.read_text(encoding="utf-8", errors="replace").splitlines()

        # Locate Elbing Vocabulary start (just before "Deywis") and end (before "VORBEMERKUNG.")
        start_idx = 11550
        end_idx = 16450
        for i in range(11500, min(11700, len(lines))):
            if lines[i].strip().startswith("Deywis"):
                start_idx = max(0, i - 4)
                break
        for i in range(start_idx, len(lines)):
            if lines[i].strip().startswith("VORBEMERKUNG"):
                end_idx = i
                break

        # Collect clean non-empty entry lines (skip page markers & editorial footnotes)
        items: list[str] = []
        for raw in lines[start_idx:end_idx]:
            s = raw.strip()
            if not s or _PAGE_MARKER_RE.match(s) or _FOOTNOTE_LINE_RE.match(s):
                continue
            if len(s) > 42 or s.startswith("Das Elbinger") or s.startswith("["):
                continue
            cleaned = _clean_token_line(s)
            if not cleaned or not any(ch.isalpha() for ch in cleaned):
                continue
            items.append(cleaned)

        # Ensure we start on German ("Got") followed by Old Prussian ("Deywis")
        if items and items[0].lower().startswith("deywis"):
            items.insert(0, "Got")

        units: list[OldPrussianUnit] = []
        pair_idx = 0
        doc_counters: dict[str, int] = {}

        i = 0
        while i + 1 < len(items):
            de_gloss = items[i]
            prg_orig = items[i + 1]
            i += 2

            norm_res = self.normalizer.normalize(prg_orig, orthography_system=self.meta.orthography_system)
            if not norm_res.text_norm or len(norm_res.text_norm) < 2:
                continue
            if not any(ch.isalpha() for ch in norm_res.text_norm):
                continue
            # Filter out obvious non-lexical OCR debris
            if re.search(r"\d", norm_res.text_norm):
                continue

            pair_idx += 1
            sec_num = (pair_idx - 1) // 50 + 1
            doc_id = f"elbing_1400_sec_{sec_num:02d}"
            doc_counters[doc_id] = doc_counters.get(doc_id, 0) + 1

            unit_type: UnitType = "phrase" if " " in norm_res.text_norm else "word"
            if unit_type == "word":
                mseg, glevel = segment_old_prussian_word(norm_res.text_norm, f"Elbing gloss: {de_gloss}")
            else:
                mseg, glevel = "", "unsegmented"

            units.append(
                OldPrussianUnit(
                    id=f"PRG-ELBING-{pair_idx:04d}",
                    source_id=self.source_id,
                    doc_id=doc_id,
                    line_num=doc_counters[doc_id],
                    dialect="pomesanian",
                    period="1300-1400",
                    script_original="latin",
                    text_original=prg_orig,
                    text_translit=norm_res.text_translit,
                    text_norm=norm_res.text_norm,
                    morph_seg=mseg,
                    gloss=de_gloss[:120],
                    gloss_status="attested",
                    boundary_gold_level=glevel,
                    translation_de=de_gloss[:200],
                    grammar_note=f"Elbing Vocabulary (Berneker 1896, pair #{pair_idx})",
                    unit_type=unit_type,
                    confidence="high" if not re.search(r"[^a-zäöüß'\-\s]", norm_res.text_norm) else "medium",
                    rules_version=norm_res.rules_version,
                )
            )

        return units
