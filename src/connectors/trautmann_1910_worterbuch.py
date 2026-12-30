"""Connector for Reinhold Trautmann (1910), Die altpreussischen Sprachdenkmäler — Wörterbuch (pp. 295-466).

Parses clean Roman Antiqua lexical headwords, monument provenance tags
(`V.` = Elbing Vocabulary / Pomesanian; `1..81` = Catechisms I-III / Samland),
grammatical inflectional tags, and German glosses (in single quotes `,Gloss'`).
"""

from __future__ import annotations

import re
from pathlib import Path

from src.connectors.base import LicenseGate
from src.database.schema import DialectId, OldPrussianUnit
from src.normalize.morphology import segment_old_prussian_word
from src.normalize.orthography import OldPrussianOrthographyNormalizer

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RAW_PATH = REPO_ROOT / "data" / "raw" / "trautmann_1910" / "trautmann_1910_djvu.txt"

_ENTRY_RE = re.compile(
    r"^(?P<head>[a-zäöüāēīōū][a-zäöüāēīōū'\-]{1,28})\s+"
    r"(?P<rest>(?:Nom\.|Akk\.|Gen\.|Dat\.|Instr\.|Vok\.|Mask\.|Fem\.|Neutr\.|Inf\.|Präs\.|Prät\.|Imper\.|Konj\.|Part\.|Adv\.|Präp\.|Pron\.|Konj\.|V\.|Gr\.|1\.|2\.|3\.|\d{1,2},|[,'][^,']{2,}).+)$"
)
_GLOSS_RE = re.compile(r"[,‚‘']([^,‚‘'\n]{2,60})'")
_GRAM_RE = re.compile(r"\b(Nom\.|Akk\.|Gen\.|Dat\.|Instr\.|Inf\.|Präs\.|Prät\.|Imper\.|Konj\.|Mask\.|Fem\.|Neutr\.|Sg\.|Pl\.|V\.\s*\d+|Gr\.\s*\d+)\b")


def _detect_dialect_and_period(rest: str) -> tuple[DialectId, str]:
    if "V." in rest or "Gr." in rest:
        return "pomesanian", "1300-1526"
    return "samland", "1545-1561"


class Trautmann1910WorterbuchConnector:
    """Parse Trautmann (1910) Old Prussian Wörterbuch (Roman Antiqua) into 5-layer units."""

    source_id: str = "trautmann_1910_worterbuch"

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
        start_idx = 18970
        end_idx = 29800
        for i in range(18800, min(19200, len(lines))):
            if lines[i].strip().startswith("abbaien"):
                start_idx = i
                break

        units: list[OldPrussianUnit] = []
        doc_counters: dict[str, int] = {}
        seq = 0
        current_letter = "a"
        pending_letter: str | None = None
        pending_count = 0

        for raw in lines[start_idx:end_idx]:
            s = re.sub(r"\s+", " ", raw).strip()
            if not s or s.startswith("—") or s.startswith("-"):
                continue
            m = _ENTRY_RE.match(s)
            if not m:
                continue

            head = m.group("head").strip()
            rest = m.group("rest").strip()
            if " s. " in s[:40]:
                continue  # skip pure cross-references ("desnimma s. kodesnimma")

            first = head[0].lower()
            if not ("a" <= first <= "z"):
                continue
            # Smooth alphabetical progression (require 2 entries before advancing cursor)
            delta = ord(first) - ord(current_letter)
            if delta < 0 or delta > 3:
                continue
            if delta > 0:
                if pending_letter == first:
                    pending_count += 1
                else:
                    pending_letter = first
                    pending_count = 1
                if pending_count >= 2 or first in {"q", "x", "y"}:
                    current_letter = first
                    pending_letter = None
                    pending_count = 0

            gm = _GLOSS_RE.search(rest)
            gloss = gm.group(1).strip(" .,;:") if gm else ""
            if not gloss:
                continue

            norm_res = self.normalizer.normalize(head, orthography_system=self.meta.orthography_system)
            if not norm_res.text_norm or len(norm_res.text_norm) < 2 or " " in norm_res.text_norm:
                continue

            dialect, period = _detect_dialect_and_period(rest)
            gram_tags = " ".join(_GRAM_RE.findall(rest)[:5])
            mseg, glevel = segment_old_prussian_word(norm_res.text_norm, gram_tags)

            doc_id = f"trautmann_1910_wb_{dialect}_{first.upper()}"
            doc_counters[doc_id] = doc_counters.get(doc_id, 0) + 1
            seq += 1

            units.append(
                OldPrussianUnit(
                    id=f"PRG-TRAU1910-WB-{seq:04d}",
                    source_id=self.source_id,
                    doc_id=doc_id,
                    line_num=doc_counters[doc_id],
                    dialect=dialect,
                    period=period,
                    script_original="latin",
                    text_original=head,
                    text_translit=norm_res.text_translit,
                    text_norm=norm_res.text_norm,
                    morph_seg=mseg,
                    gloss=gloss[:120],
                    gloss_status="attested",
                    boundary_gold_level=glevel,
                    translation_de=gloss[:200],
                    grammar_note=gram_tags[:120],
                    unit_type="word",
                    confidence="high" if not re.search(r"[^a-zäöüāēīōū'\-]", norm_res.text_norm) else "medium",
                    rules_version=norm_res.rules_version,
                )
            )

        return units
