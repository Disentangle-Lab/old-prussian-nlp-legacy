"""Pydantic v2 schema for the Old Prussian (prg / prus1238) multi-layer linguistic database.

Enforces 5 separate, immutable linguistic layers (never overwriting `text_original`):
  1. `text_original`  — untouched diplomatic text from primary source (Berneker 1896 / Trautmann 1910)
  2. `text_translit`  — cleaned NFC diplomatic form (whitespace/quotes/long-s normalized, case preserved)
  3. `text_norm`      — versioned normalized surface form (NFC, lowercase, rules in orthography_rules.v1.json)
  4. `morph_seg`      — Baltic morpheme segmentation preserving '=' (clitic) and '-' (affix/prefix)
  5. `gloss`          — German/English gloss from primary edition
"""

from __future__ import annotations

import unicodedata
from typing import Literal

from pydantic import BaseModel, Field, field_validator

DialectId = Literal["pomesanian", "samland", "unknown"]
ScriptType = Literal["latin"]
UnitType = Literal["word", "phrase", "sentence"]
GlossStatus = Literal["attested", "analysis", "unverified"]
BoundaryGoldLevel = Literal["full_gold", "partial_gold_clitic", "unsegmented"]
ConfidenceLevel = Literal["high", "medium", "low"]


class OldPrussianUnit(BaseModel):
    """A single traceable multi-layer Old Prussian linguistic unit."""

    id: str = Field(..., min_length=1, description="Unique stable unit ID, e.g., PRG-ELBING-0001")
    source_id: str = Field(..., min_length=1, description="Source ID from config/sources_catalog.json")
    doc_id: str = Field(..., min_length=1, description="Document/section/page ID for leak-free splits")
    line_num: int = Field(..., ge=1, description="1-based entry or line index inside doc_id")
    dialect: DialectId = Field(..., description="Old Prussian dialect: pomesanian (Elbing) | samland (Catechisms)")
    period: str = Field(..., min_length=1, description="Attestation year/period, e.g., '1300-1400', '1545', '1561'")
    script_original: ScriptType = Field(default="latin")

    # 5 immutable linguistic layers
    text_original: str = Field(..., min_length=1, description="Layer 1: Untouched diplomatic text")
    text_translit: str = Field(..., min_length=1, description="Layer 2: Cleaned NFC diplomatic form")
    text_norm: str = Field(..., min_length=1, description="Layer 3: Versioned normalized surface form (NFC)")
    morph_seg: str = Field(default="", description="Layer 4: Baltic morpheme segmentation preserving '=' and '-'")
    gloss: str = Field(default="", description="Layer 5: Primary gloss (German/English)")

    gloss_status: GlossStatus = Field(default="attested")
    boundary_gold_level: BoundaryGoldLevel = Field(default="unsegmented")
    translation_de: str = Field(default="", description="German translation / gloss from 1545/1561/Elbing/Trautmann")
    grammar_note: str = Field(default="", description="Grammatical tag or monument reference (e.g., Nom. Sg., V. 427)")
    unit_type: UnitType = Field(default="word")
    confidence: ConfidenceLevel = Field(default="high")
    rules_version: str = Field(default="1.0.0")

    @field_validator("text_original", "text_translit", "text_norm", "source_id", "doc_id")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Field must be non-empty")
        return s

    @field_validator("text_translit", "text_norm", "morph_seg")
    @classmethod
    def _enforce_nfc(cls, v: str) -> str:
        return unicodedata.normalize("NFC", v.strip())


CSV_COLUMNS: list[str] = [
    "id",
    "source_id",
    "doc_id",
    "line_num",
    "dialect",
    "period",
    "script_original",
    "text_original",
    "text_translit",
    "text_norm",
    "morph_seg",
    "gloss",
    "gloss_status",
    "boundary_gold_level",
    "translation_de",
    "grammar_note",
    "unit_type",
    "confidence",
    "rules_version",
]
